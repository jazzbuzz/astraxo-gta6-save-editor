'use strict';
// No packages, server, browser process, or network needed: node ui/selftest.cjs
// This DOM harness validates generated markup and interactions, not browser layout.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const here = __dirname;
const decode = s => String(s).replace(/&quot;/g,'"').replace(/&#39;/g,"'").replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');
const voids = new Set(['area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr']);
let assertions = 0;
function check(value,message) { assertions++; assert.ok(value,message); }
// upload_changed's detail as the engine sends it for the file sdimg_SAVEDATASARC0001 (engine/app.py guard_detail): pay for an
// account that can pay or whose limits are not known, none for one with no save to use (no_save_to_use). Copies, kept in
// sync: reviewChecks finds their text in app.py, and engine\test_paid_by_content.py V3b compares them with guard_detail.
const ENGINE_DETAIL = {
  pay:"sdimg_SAVEDATASARC0001 changed after Upload was pressed, so it was not sent (a free upload sends only the PS5's own files). Press Restore original first to send them for free; Upload again sends this file as it is and uses one of your saves.",
  none:"sdimg_SAVEDATASARC0001 changed after Upload was pressed, so it was not sent (a free upload sends only the PS5's own files). Press Restore original first to send them for free."
};
class Element {
  constructor(tag,attrs = {},doc = null) { this.tagName = tag.toUpperCase(); this.attrs = attrs; this.doc = doc; this.children = []; this.listeners = {}; this.parent = null; this.textContent = ''; this.selectionStart = 0; this.selectionEnd = 0; }
  get id() { return this.attrs.id || ''; }
  get dataset() { return Object.fromEntries(Object.entries(this.attrs).filter(([k])=>k.startsWith('data-')).map(([k,v])=>[k.slice(5).replace(/-([a-z])/g,(_,c)=>c.toUpperCase()),v])); }
  get value() { return this._value ?? this.attrs.value ?? (this.tagName === 'SELECT' ? (this.children.find(c=>'selected' in c.attrs) || this.children[0])?.value : ''); }
  set value(value) { this._value = value; }
  get disabled() { return 'disabled' in this.attrs; }
  set disabled(v) { if (v) this.attrs.disabled = ''; else delete this.attrs.disabled; }
  get checked() { return 'checked' in this.attrs; }
  set checked(v) { if (v) this.attrs.checked = ''; else delete this.attrs.checked; }
  get open() { return 'open' in this.attrs; }
  set open(v) { if (v) this.attrs.open = ''; else delete this.attrs.open; }
  get innerHTML() { return this._html || ''; }
  set innerHTML(html) { this._html = html; this.children = parse(html,this.doc); this.children.forEach(c=>c.parent = this); }
  setAttribute(k,v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k] ?? null; }
  addEventListener(type,fn) { (this.listeners[type] ||= []).push(fn); }
  focus() { this.doc.activeElement = this; }
  setSelectionRange(start,end) { this.selectionStart = start; this.selectionEnd = end; }
  matches(selector) {
    let s = selector.trim();
    const descendant = s.match(/^(\.[\w-]+)\s+(.+)$/);
    if (descendant) {
      if (!this.matches(descendant[2])) return false;
      for (let ancestor = this.parent; ancestor; ancestor = ancestor.parent) if (ancestor.matches(descendant[1])) return true;
      return false;
    }
    if (s.includes(':not(:disabled)')) { if (this.disabled) return false; s = s.replace(':not(:disabled)',''); }
    const attrs = [...s.matchAll(/\[([^=\]]+)(?:="([^"]*)")?\]/g)];
    for (const [,key,value] of attrs) if (!(key in this.attrs) || (value !== undefined && this.attrs[key] !== value)) return false;
    s = s.replace(/\[[^\]]+\]/g,'');
    if (s.startsWith('#')) return this.id === s.slice(1);
    if (s.startsWith('.')) return (this.attrs.class || '').split(/\s+/).includes(s.slice(1));
    return !s || s === '*' || this.tagName.toLowerCase() === s;
  }
  closest(selector) { return this.matches(selector) ? this : this.parent?.closest(selector) || null; }
  querySelectorAll(selector) {
    const result = [], selectors = selector.split(',').map(s=>s.trim());
    const visit = el => { for (const child of el.children) { if (selectors.some(s=>child.matches(s))) result.push(child); visit(child); } };
    visit(this); return result;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  appendChild(child) { child.parent = this; child.parentNode = this; this.children.push(child); return child; }   // the 3D stage's own element
}
function parse(html,doc) {
  const wrapper = new Element('fragment',{},doc), stack = [wrapper];
  const tokens = html.match(/<!--[\s\S]*?-->|<![^>]*>|<[^>]*>|[^<]+/g) || [];
  for (const token of tokens) {
    if (/^<!/.test(token)) continue;
    if (token.startsWith('</')) {
      const tag = token.match(/^<\/([\w-]+)/)[1].toUpperCase();
      assert.equal(stack.at(-1).tagName,tag,`Unbalanced HTML near ${token}`); stack.pop(); continue;
    }
    if (!token.startsWith('<')) { stack.at(-1).textContent += decode(token); continue; }
    const match = token.match(/^<([\w-]+)([\s\S]*?)\/?\s*>$/);
    assert.ok(match,`Invalid tag: ${token}`);
    const [,tag,raw] = match, attrs = {};
    for (const a of raw.matchAll(/([^\s=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s]+)))?/g)) {
      assert.ok(!(a[1] in attrs),`Duplicate attribute ${a[1]}`);
      attrs[a[1]] = decode(a[2] ?? a[3] ?? a[4] ?? '');
    }
    const el = new Element(tag,attrs,doc); el.parent = stack.at(-1); stack.at(-1).children.push(el);
    if (!voids.has(tag.toLowerCase()) && !token.endsWith('/>')) stack.push(el);
  }
  assert.equal(stack.length,1,'Unclosed HTML tags');
  return wrapper.children;
}
// Inspect save (2026-12-10; a user: "can i inspect whats in them?"): its page in 10 languages (read only, no Trial label),
// the report in groups, Copy as text with the same groups, a save that cannot be read, the ways in (Save Doctor's toolbar,
// a save's card in Save Swap), the demo scenes leave the page and Save Swap's list as they found them, and the real
// transport (POST /api/inspect {slot} or {source} only, nothing else written).
async function inspectChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const h = createHarness(), D = h.sandbox.SaveDemo, EN = h.sandbox.UI_COPY.en;
  const tv = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => k in v ? String(v[k]) : m);
  const q = s => h.root.querySelector(s), qa = s => h.root.querySelectorAll(s);
  const KEYS = ['insName','insTitle','insIntro','insZipHint','insCopy','insWatch','insWatchNone','insCantRead','insReadOnly','insCheatsV'];
  // 1. the page in every language, in both scenes: its title, 8 groups, no Trial label, read only
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    h.language(lang); const T = h.sandbox.UI_COPY[lang];
    check(lang === 'en' || KEYS.every(k=>T[k] && T[k] !== EN[k]), `${lang}: Inspect save copy translated`);
    for (const sc of ['inspect','inspect_source']) {
      h.scenario(sc);
      check(q('#screen-title')?.textContent === T.insTitle && q('.ins-page') && qa('.ins-group').length === 8 && !q('.trial-chip') && !h.root.innerHTML.includes('undefined')
        && deep(q('.ins-page')).includes(T.insReadOnly) && deep(q('.ins-page')).includes(T.insZipHint) && q('[data-action="insCopy"]')?.textContent === T.insCopy,
        `${lang}/${sc}: the Inspect save page (8 groups, Copy as text, read only, no Trial label)`);
    }
  }
  h.language('en');
  // 2. the page's save: the numbers of the report, its cars, its findings from Save Doctor
  h.scenario('inspect');
  const r = D.inspect('slot','sdimg_SAVEDATASARC0001'), grp = k => q(`.ins-group[data-k="${k}"]`);
  check(qa('.ins-group').map(g=>g.attrs['data-k']).join() === 'basics,money,cars,clothes,weapons,cheats,progress,watch', 'Inspect: the groups in order', qa('.ins-group').map(g=>g.attrs['data-k']));
  check(q('[data-action="insPick"][data-kind="slot"][data-id="sdimg_SAVEDATASARC0001"]')?.attrs['aria-checked'] === 'true', 'Inspect: the page\'s save is picked');
  check(deep(grp('money')).includes('$10,690') && deep(grp('money')).includes(tv(EN.insCash,{who:'Lucia'})) && deep(grp('money')).includes('$2,444'), 'Inspect: bank and cash per character');
  check(deep(grp('basics')).includes('57.3%') && deep(grp('basics')).includes(`${r.basics.missionsDone} / ${r.basics.missions.length}`) && deep(grp('basics')).includes('✗ Bird in the Hand'), 'Inspect: story %, missions done and the mission list');
  const carList = grp('cars').querySelector('.ins-list');
  check(carList && carList.querySelectorAll('li').length === 4 && deep(carList).includes('Paradise Garage') && deep(carList).includes('Turbo, Transmission, Nitrous') && deep(carList).includes(EN.insTracker), 'Inspect: each car with its garage, upgrades and tracker');
  check(deep(grp('cheats')).includes('25 / 62') && deep(grp('weapons')).includes("Duke 556 (Raul's CQB 556)"), 'Inspect: cheats and weapons with their finish');
  const watch = grp('watch').querySelectorAll('li');
  check(watch.length === r.watch.problems.length && deep(watch[1]).includes(tv(EN.docStoryT,{who:'Lucia'})) && deep(watch[1]).includes('Bird in the Hand') && deep(grp('watch')).includes(`${r.watch.score}/100`),
    'Inspect: watch out lists Save Doctor\'s findings in its words (story clothes before Bird in the Hand) and the health score');
  // 3. Copy as text: the same groups as plain text
  let copied = '';
  h.sandbox.navigator.clipboard = {writeText:async text=>{ copied = text; }};
  h.click('[data-action="insCopy"]'); await flush(); await flush();
  check(['Money','Cars','Watch out','Cheats unlocked: 25 / 62',`${EN.bank}: $10,690`,'  - Pegassi Toros'].every(x=>copied.includes(x)) && copied.startsWith(EN.insName + ': Fresh Start')
    && !copied.includes('undefined') && h.root.querySelectorAll('.toast').some(x=>deep(x).includes(EN.insCopied)), 'Copy as text: the report as plain text, then a toast', copied.slice(0, 300));
  // 4. another save: a save from Save Swap, and one that cannot be read
  h.click('[data-action="insPick"][data-kind="source"][data-id="demo-swap-1"]'); await flush();
  check(deep(grp('money')).includes('$998,826,122') && q('.ins-of') && deep(q('.ins-of')).includes('Friend_99') && deep(grp('watch')).includes(EN.insWatchNone), 'Inspect: a save from Save Swap, its own numbers, nothing to watch out for');
  check(deep(grp('progress')).includes('1,607 / 1,607') && grp('money').querySelectorAll('dd').some(x=>x.textContent === '$0'), 'Inspect: a save from Save Swap keeps its progress part; no cash row shows $0');
  copied = '';
  h.click('[data-action="insCopy"]'); await flush(); await flush();
  check(copied.startsWith(EN.insName + ': (Autosave) Back to the Coast\n') && copied.includes('$998,826,122') && !copied.includes('Friend_99') && !copied.includes('memory.dat'),
    'Copy as text of a save from Save Swap: no user name and no file name in it (the page still shows them)', copied.slice(0, 200));
  delete h.sandbox.navigator.clipboard;
  h.click('[data-action="insPick"][data-kind="source"][data-id="demo-swap-4"]'); await flush();
  check(deep(h.root).includes(EN.insCantRead) && !q('.ins-group') && !q('[data-action="insCopy"]'), 'Inspect: a save that cannot be read says so, nothing to copy');
  // 5. the demo scenes leave the page and Save Swap's list as they found them
  h.scenario('edit');
  check(!q('.ins-page') && q('[data-action="swapLoad"]') && !q('[data-swap]'), 'Inspect: the next scene leaves the page and the Save Swap list unloaded');
  // 6. the ways in: Save Doctor's toolbar (also with no save downloaded), a save's card in Save Swap
  h.scenario('doctor');
  check(q('.doc-page .toolbar [data-action="inspectOpen"]')?.textContent === EN.insName, 'Save Doctor\'s toolbar has Inspect save');
  h.click('.doc-page .toolbar [data-action="inspectOpen"]'); await flush();
  check(q('.ins-page') && q('[data-action="insPick"][data-kind="slot"][aria-checked="true"]') && qa('.ins-group').length === 8, 'Inspect save from Save Doctor opens with the page\'s save read');
  h.click('[data-action="closeView"]');
  check(!q('.ins-page'), 'Back leaves Inspect save');
  h.scenario('download'); h.click('#nav-doctor');
  check(q('.doc-empty') && q('.toolbar [data-action="inspectOpen"]'), 'Save Doctor with no save downloaded still offers Inspect save');
  h.click('.toolbar [data-action="inspectOpen"]'); await flush();
  check(q('.ins-page') && !q('[data-kind="slot"]') && q('[data-action="insPick"][data-kind="source"]') && deep(q('.ins-page')).includes(EN.insPickOne), 'with no save downloaded: the saves on this PC to pick from');
  h.scenario('edit'); h.click('[data-action="swapLoad"]'); await flush();
  h.click('[data-action="swapInfo"][data-id="demo-swap-3"]');
  check(q('.si-card [data-action="inspectOpen"][data-ins="demo-swap-3"]'), 'a save\'s card in Save Swap has Inspect save');
  h.click('.si-card [data-action="inspectOpen"]'); await flush();
  check(q('.ins-page') && !q('.si-card') && q('[data-action="insPick"][data-kind="source"][data-id="demo-swap-3"]')?.attrs['aria-checked'] === 'true' && qa('.ins-group').length === 8, 'Inspect save from the card: the card closes and that save is read');
  h.scenario('edit');
  check(h.fetches.length === 0, 'Inspect save in the demo makes no request');
  // 7. the real transport: {slot} for the page's save, {source} for a save of Save Swap; nothing else is sent
  { const sent = [], rr = createHarness(false); await flush();
    const server = rr.sandbox.SaveDemo.create('edit').state;
    rr.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') {
        const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        if (url === '/api/inspect' && body.source === 'demo-swap-3') {     // a save from a folder; story % and Jason's guns did not read
          const x = JSON.parse(JSON.stringify(D.inspect('source', body.source)));
          x.user = 'Folder: Mandy 1.2B cars'; x.file = 'SARC0001'; x.subtitle = 'Fresh Start'; x.basics.story = null; x.weapons[1].guns = null; x.missing = ['basics.story','weapons.Jason.guns'];
          return {ok:true,json:async()=>x};
        }
        if (url === '/api/inspect') return {ok:true,json:async()=>JSON.parse(JSON.stringify(body.slot ? D.inspect('slot', body.slot) : D.inspect('source', body.source)))};
        if (url === '/api/swap_sources') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.swapSources()))};
        if (url === '/api/doctor') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.doctor(body.slot)))};
        return {ok:true,json:async()=>({})};
      }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    await rr.timeouts.pop().fn(); await flush();
    rr.click('#nav-doctor'); await flush();
    rr.click('.doc-page .toolbar [data-action="inspectOpen"]'); await flush(); await flush();
    const one = sent.filter(p=>p.url === '/api/inspect');
    check(one.length === 1 && Object.keys(one[0].body).join() === 'slot' && server.slots.some(s=>s.file === one[0].body.slot), 'Real: Inspect save posts /api/inspect {slot} for the page\'s save', one);
    check(rr.root.querySelectorAll('.ins-group').length === 8, 'Real: the report shows');
    rr.click('[data-action="insPick"][data-kind="source"][data-id="demo-swap-2"]'); await flush(); await flush();
    const two = sent.filter(p=>p.url === '/api/inspect');
    check(two.length === 2 && JSON.stringify(two[1].body) === '{"source":"demo-swap-2"}', 'Real: a save of Save Swap posts /api/inspect {source}', two);
    // a save added from a folder (user "Folder: <its name>"), with two values whose reader failed
    let copiedR = '';
    rr.sandbox.navigator.clipboard = {writeText:async text=>{ copiedR = text; }};
    rr.click('[data-action="insPick"][data-kind="source"][data-id="demo-swap-3"]'); await flush(); await flush();
    const gaps = tv(EN.insMissing,{list:`${EN.insStory}, ${tv(EN.insGuns,{who:'Jason'})}`});
    check(deep(rr.root.querySelector('.ins-of')).includes('Folder: Mandy 1.2B cars') && deep(rr.root.querySelector('.ins-page .banner')).includes(gaps)
      && rr.root.querySelectorAll('.ins-group').length === 8, 'Real: a save from a folder shows whose it is, and names the values that could not be read', gaps);
    rr.click('[data-action="insCopy"]'); await flush(); await flush();
    check(copiedR.startsWith(EN.insName + ': Fresh Start\n') && copiedR.includes(gaps) && !/Mandy|Folder|SARC0001|Friend_99|memory\.dat|Player/.test(copiedR),
      'Real: Copy as text of a save from a folder has no folder, user or file name', copiedR.slice(0, 200));
    check(sent.every(p=>['/api/doctor','/api/swap_sources','/api/inspect'].includes(p.url)), 'Real: Inspect save sends nothing else (no edit, no job)', sent.map(p=>p.url)); }
  // 7b. 2026-12-11 review (page-logic-6): the same file name is another save after a new revision, another PSN user or
  // another console: Inspect save reads it again and never shows the old report, also while its page is open
  { const sent = [], rr = createHarness(false); await flush();
    const server = rr.sandbox.SaveDemo.create('edit').state; let k = 0;
    rr.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        if (url === '/api/inspect') { const x = JSON.parse(JSON.stringify(body.slot ? D.inspect('slot', body.slot) : D.inspect('source', body.source))); x.subtitle = 'Report ' + (++k); return {ok:true,json:async()=>x}; }
        if (url === '/api/swap_sources') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.swapSources()))};
        if (url === '/api/doctor') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.doctor(body.slot)))};
        return {ok:true,json:async()=>({})}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))}; };
    await rr.timeouts.pop().fn(); await flush();
    const open = async () => { rr.click('#nav-doctor'); await flush(); rr.click('.doc-page .toolbar [data-action="inspectOpen"]'); await flush(); await flush(); };
    const asks = () => sent.filter(p=>p.url === '/api/inspect').length, of = () => deep(rr.root.querySelector('.ins-of'));
    const poll = async () => { await rr.timeouts.pop().fn(); await flush(); await flush(); await flush(); };
    await open();
    const file = sent.find(p=>p.url === '/api/inspect')?.body.slot, slot = () => server.slots.find(s=>s.file === file);
    rr.click('[data-action="closeView"]'); await flush(); await open();
    check(file && asks() === 1 && of().includes('Report 1'), 'Real (review): Inspect save opened again with nothing changed shows its report without reading it again', asks());
    for (const [what, change] of [['a new revision', ()=>{ slot().revision = String(Number(slot().revision) + 1); }], ['another PSN user', ()=>{ server.user = {...server.user, id:'review-user-2'}; }], ['another console', ()=>{ server.console = {...server.console, host:'192.168.1.77'}; }]]) {
      const n = asks(); rr.click('[data-action="closeView"]'); await flush(); change(); await poll(); await open();
      check(asks() === n + 1 && of().includes('Report ' + (n + 1)) && !of().includes('Report ' + n), `Real (review): after ${what} (same file name), Inspect save reads the save again and does not show the old report`, [n, asks(), of()]); }
    { const n = asks(); slot().revision = String(Number(slot().revision) + 1); await poll();
      check(asks() === n + 1 && of().includes('Report ' + (n + 1)), 'Real (review): while Inspect save is open, a new revision of the save is read again; the old report goes', [n, asks(), of()]); } }
  // 7c. 2026-12-11 repair (page-logic-6): each Prepare changes the file Inspect save reads, as the engine does it: the revision
  // stays and modified stays true after the first one; editedAt and changes are new. A second Prepare is read again too. And
  // an answer for the save before a change that comes late is never shown for the save after it
  { const sent = [], held = [], rr = createHarness(false); await flush();
    const server = rr.sandbox.SaveDemo.create('edit').state; let k = 0, hold = false;
    rr.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        if (url === '/api/inspect') { const x = JSON.parse(JSON.stringify(D.inspect('slot', body.slot))); x.subtitle = 'Report ' + (++k); const res = {ok:true,json:async()=>x}; return hold ? new Promise(go=>held.push(()=>go(res))) : res; }
        if (url === '/api/swap_sources') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.swapSources()))};
        if (url === '/api/doctor') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.doctor(body.slot)))};
        return {ok:true,json:async()=>({})}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))}; };
    await rr.timeouts.pop().fn(); await flush();
    const open = async () => { rr.click('#nav-doctor'); await flush(); rr.click('.doc-page .toolbar [data-action="inspectOpen"]'); await flush(); await flush(); };
    const asks = () => sent.filter(p=>p.url === '/api/inspect').length, of = () => deep(rr.root.querySelector('.ins-of'));
    const poll = async () => { await rr.timeouts.pop().fn(); await flush(); await flush(); await flush(); };
    await open();
    const file = sent.find(p=>p.url === '/api/inspect')?.body.slot, slot = () => server.slots.find(s=>s.file === file), rev = slot()?.revision;
    const prep = (at, changes) => Object.assign(slot(), {modified:true, editedAt:at, changes});
    rr.click('[data-action="closeView"]'); await flush(); prep(1795500000, [{kind:'bank',from:5000,to:10000}]); server.readyToUpload = true; await poll(); await open();
    check(file && asks() === 2 && of().includes('Report 2'), 'Real (review): after the first Prepare, Inspect save reads the save again', [asks(), of()]);
    rr.click('[data-action="closeView"]'); await flush(); prep(1795500600, [{kind:'bank',from:5000,to:10000},{kind:'cash',from:20000,to:90000}]); await poll(); await open();
    check(slot().revision === rev && asks() === 3 && of().includes('Report 3') && !of().includes('Report 2'),
      'Real (review): after a second Prepare (same revision, prepared before too), Inspect save reads the save again and does not show the first Prepare\'s report', [asks(), of()]);
    rr.click('[data-action="closeView"]'); await flush(); prep(1795500600, [{kind:'bank',from:5000,to:10000},{kind:'cash',from:20000,to:90000},{kind:'savings',from:7000,to:9000}]); await poll(); await open();
    check(asks() === 4 && of().includes('Report 4'), 'Real (review): a Prepare in the same second with other changes is read again too', [asks(), of()]);
    // 2026-12-11 second check (reviewer): the engine gives one changed outfit place the same change list at every Prepare
    // ([{kind:'outfit_editor',from:0,to:1}]), so only the saved-at time tells two such Prepares apart: a page without it would show the old report
    rr.click('[data-action="closeView"]'); await flush(); prep(1795501200, [{kind:'bank',from:5000,to:10000},{kind:'cash',from:20000,to:90000},{kind:'savings',from:7000,to:9000}]); await poll(); await open();
    check(asks() === 5 && of().includes('Report 5') && !of().includes('Report 4'),
      'Real (review): a later Prepare with the same change list (only its saved-at time is new) is read again too', [asks(), of()]);
    { const n = asks(); rr.click('[data-action="closeView"]'); await flush(); slot().revision = String(Number(slot().revision) + 1); await poll(); hold = true; await open();   // the read of this save waits
      rr.click('[data-action="closeView"]'); await flush(); slot().revision = String(Number(slot().revision) + 1); await poll(); await open();   // the save changed: read again
      const two = asks() === n + 2 && held.length === 2;
      held.shift()?.(); await flush(); await flush(); await flush();   // the answer for the save before the change comes late
      const mid = of();
      hold = false; held.shift()?.(); await flush(); await flush(); await flush();
      check(two && !mid.includes('Report ' + (n + 1)) && of().includes('Report ' + (n + 2)),
        'Real (review): an answer for the save before a change that comes late is never shown; the read of the changed save is', [n, asks(), mid, of()]); } }
  // 8. no PS5 chosen yet: Save Swap's list needs one (/api/swap_sources), so the page says so instead of "no saves"
  { const sent = [], rr = createHarness(false); await flush();
    const server = {...rr.sandbox.SaveDemo.create('download').state, console:null, paired:false, hasSession:false};
    rr.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') { sent.push(url); return {ok:true,json:async()=>({})}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    await rr.timeouts.pop().fn(); await flush();
    rr.click('#nav-doctor'); await flush();
    rr.click('.toolbar [data-action="inspectOpen"]'); await flush();
    const page = deep(rr.root.querySelector('.ins-page'));
    check(page.includes(EN.insNoPs5) && !page.includes(EN.insNone) && !sent.includes('/api/swap_sources') && !sent.includes('/api/inspect'),
      'Real, no PS5 chosen: Inspect save says to connect the PS5 first (not "no saves"), and asks for no list', [page.slice(0, 200), sent]); }
  console.log('PASS: Inspect save (its page in 10 languages, read only, 8 groups, Copy as text, a save that cannot be read, from Save Doctor and from a save\'s card in Save Swap, real transport {slot} / {source}).');
}
// 2026-12-10 Exploration pack (Trial, Whiteshark's contribution; engine explore_trials): six 0/1 cards in their own titled
// group in Trophies & Map, a locked WAiNK card that cannot be turned on, the trophy question for races / ranges / drones
// and Explore everything, Max everything leaves all six off, the Review line, the 0 -> 1 change Prepare sends, the credits
// 2026-12-10, the review of the car pages: every point has a check that fails without its fix
// the car list as the engine sends it (neon_vehicles.pack_studio): every list of parts once, in `studio`
// (the demo's parts lack label, group, ok, pics or spots that the engine always sends: they are filled in first)
function engineShape(cat) {
  for (const c of cat.items) for (const [n, x] of Object.entries(c.studio?.mods || {})) Object.assign(x,{label:x.label ?? n,group:x.group ?? 'body',now:x.now ?? null,ok:x.ok ?? [],pics:x.pics ?? [],spots:x.spots ?? {}});
  return cat;
}
function packCatalog(cat) {
  engineShape(cat);
  const T = {slots:[],opts:[],sets:[]}, ref = (t, v)=>{ const k = JSON.stringify(v), i = T[t].findIndex(x=>JSON.stringify(x) === k); return i < 0 ? T[t].push(v) - 1 : i; };
  for (const c of cat.items) { if (!c.studio) continue;
    const {mods = {}, paints, rimsOk, paintsOk, paintNames, ...own} = c.studio, lists = Object.fromEntries(Object.entries({paints,rimsOk,paintsOk,paintNames}).filter(([,v])=>v !== undefined));
    const set = ref('sets',{...lists, mods:Object.entries(mods).map(([n, x])=>[ref('slots',[n,x.label,x.group]),ref('opts',x.opts),x.ok.map(h=>x.opts.findIndex(o=>o[0] === h)),x.pics.map(p=>x.opts.findIndex(o=>o[1] === p)),x.spots])});
    c.studio = {...own, set, now:Object.fromEntries(Object.entries(mods).filter(([,x])=>x.now).map(([n, x])=>[n,x.now]))}; }
  return Object.assign(cat,{studio:T});
}
async function carReviewChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const D = createHarness().sandbox.SaveDemo, copyOf = x => JSON.parse(JSON.stringify(x)), all = [];
  const part = async(name, fn) => { try { await fn(); } catch (e) { all.push(`${name}: ${e.message}`); } };
  // the real page on a save of three cars the user owns (A and B are the Emerus, C is the Akane) and this catalog
  const open = async change => {
    const st = copyOf(D.create('car_versions').state), cat = copyOf(D.catalog('vehicles',0,'car_versions',st.policy)), sent = [], of = id => cat.items.find(x=>x.id === id);
    const own = (k, plate) => ({k,plate,plateWhy:null,plateTrial:false,rim:null,paint:null,mods:{}}), mine = (g, id, k, plate) => ({...cat.mine[0],g,id,name:of(id).name,game:of(id).game || of(id).name,k,plate,plateWhy:null,plateTrial:false,where:'garage',garage:'Vinewood house',street:false,drive:[],driveN:{},last:false,pending:false,swap:true});
    for (const x of cat.items) { x.own = []; x.owned = false; }
    Object.assign(of('emerus'),{owned:true,own:[own('000000aa','AAA  111'),own('000000bb','BBB  222')]}); Object.assign(of('akane'),{owned:true,own:[own('000000cc','CCC  333')]});
    cat.mine = [mine('91','emerus','000000aa','AAA  111'),mine('92','emerus','000000bb','BBB  222'),mine('93','akane','000000cc','CCC  333')]; cat.garages = [];
    st.slots[0].items.push({src:'garagemove',inv:0,idx:0,kind:'garagemove',name:'Cars moved between garages',value:0,max:1,garages:1});      // Remove needs the engine's row
    if (change) change({cat,st,of});
    const r = createHarness(false); await flush();
    r.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { sent.push({url,body:JSON.parse(options.body || '{}')}); return {ok:true,json:async()=>copyOf(url === '/api/catalog' ? (JSON.parse(options.body || '{}').kind === 'vehicles' ? packCatalog(copyOf(cat)) : cat) : {})}; } return {ok:true,json:async()=>copyOf(st)}; };
    await r.timeouts.pop().fn(); await flush(); r.click('[data-action="edCat"][data-cat="vehicles"]'); await flush(); await flush();
    const Q = s => r.root.querySelector(s), A = s => r.root.querySelectorAll(s), EN = r.sandbox.UI_COPY.en, click = async s => { r.click(s); await flush(); };
    const studio = async(sel, tab = 'plate') => { await click(sel); await click(`[data-action="studioTab"][data-tab="${tab}"]`); };
    const plate = async(sel, v) => { await studio(sel); const b = Q('#studio-plate'); b.value = v; r.dispatch('input', b); const say = r.doc.getElementById('st-plate-msg').textContent; await click('[data-action="studioDone"]'); return say; };
    const add = async id => { await click('[data-action="scOpen"]'); const f = of(id).fam; if (!Q('#vf-a-' + id)) { if (Q('#vf-b-' + f)) await click('#vf-b-' + f); } await click(Q('#vf-a-' + id) ? '#vf-a-' + id : `[data-action="scAdd"][data-id="${id}"]`); if (Q('[data-action="scClose"]')) await click('[data-action="scClose"]'); };
    const prepare = async() => { await click('[data-action="patch"]'); return sent.find(p=>p.url === '/api/patch')?.body.changes || []; };
    return {r,Q,A,EN,click,studio,plate,add,prepare,sent,clash:()=>deep(r.doc.getElementById('cat-error'))};
  };
  await part('packed list', async() => { const src = fs.readFileSync(path.join(here,'app.js'),'utf8'), a = src.indexOf('  function unpackCatalog(d) {'), unpack = new Function(src.slice(a, src.indexOf('\n  }\n', a) + 4) + '; return unpackCatalog;')();
    const st = D.create('car_versions').state, cat = engineShape(copyOf(D.catalog('vehicles',0,'car_versions',st.policy))), packed = packCatalog(copyOf(cat));
    const n = cat.items.filter(x=>Object.keys(x.studio?.mods || {}).length).length;
    check(n > 1 && packed.studio.opts.length && packed.items.every(x=>!x.studio || !x.studio.mods),'(the demo cars have parts, and the packed list names them once)');
    assert.deepEqual(unpack(copyOf(packed)), cat); check(true,'The packed car list opens to exactly the old one');
    assert.deepEqual(unpack(copyOf(cat)), cat); check(true,'and a list that is not packed stays as it is'); });
  await part('3 refused car', async() => { const st = copyOf(D.create('car_versions').state); st.job = {...st.job, kind:'patch', status:'error', stage:'error', error:{code:'save_no_plate_parts',detail:'Car: Pulsebike (AAA 111)'}};
    const r = createHarness(false); await flush(); r.sandbox.fetch = async()=>({ok:true,json:async()=>copyOf(st)}); await r.timeouts.pop().fn(); await flush();
    check(deep(r.root.querySelector('.error-detail')).includes('Car: Pulsebike (AAA 111)') && deep(r.root).includes(r.sandbox.UI_COPY.en.errors.save_no_plate_parts),'A refused Prepare names the car it is about'); });
  await part('1 two versions', async() => { const p = await open(); await p.add('tempesta'); await p.add('tempesta_u_valiant_tempesta');
    const ch = (await p.prepare()).find(c=>c.src === 'phone');
    check(ch && JSON.stringify(ch.pick) === JSON.stringify(['tempesta','tempesta_u_valiant_tempesta']),'Two versions of one model go in with one Prepare, each as itself'); });
  await part('1 trials closed', async() => { const p = await open(({cat,st,of}) => { st.policy.trials = false; for (const x of cat.items) if (x.fam === 'tempesta') Object.assign(x,{trial:null,flags:[],proof:'ok',locked:false}); Object.assign(of('emerus_u_black_widow_emerus'),{trial:null,flags:[],locked:false}); });
    await p.click('[data-action="scOpen"]'); check(!p.Q('#vf-b-emerus') && !p.A('[data-action="scAdd"]').some(b=>b.attrs['data-id'] === 'emerus_u_black_widow_emerus'),'Trials closed: no second car of a model the save has (the engine refuses it)');
    await p.click('#vf-b-tempesta'); await p.click('#vf-a-tempesta');
    check(deep(p.Q('.vf-one')).includes('Tempesta') && !p.A('.vf-row').some(x=>x.querySelector('[data-action="scAdd"]')),'Trials closed: one version of a car, with one sentence why'); });
  const A = '[data-action="studioOpen"][data-own="000000aa"]', B = '[data-action="studioOpen"][data-own="000000bb"]', C = '[data-action="studioOpen"][data-own="000000cc"]';
  // Review: its list, the Trial chips in it and its Trial picks line ('' when there is none)
  const rvList = p => p.r.doc.getElementById('review-list'), rvTrials = p => rvList(p) ? rvList(p).querySelectorAll('.trial').length : -1;
  const rvFoot = p => rvList(p)?.querySelector('.basket-trial') ? deep(rvList(p).querySelector('.basket-trial')) : '';
  await part('2 removed car', async() => { const p = await open(); check((await p.plate(A,'CCC 333')).includes('CCC 333') && p.clash().includes('CCC 333'),'(a plate another car keeps is refused)');
    await p.click('[data-action="scGo"][data-g="93"]');
    check(!p.clash().includes('CCC 333') && !p.Q('[data-action="patch"]').disabled,'The plate of a car that is removed can be used again');
    await p.studio(A); check(p.r.doc.getElementById('st-plate-msg').textContent === p.EN.stPlateOk,'and the plate box says it fits'); });
  await part('2 trade', async() => { const p = await open(); await p.plate(A,'BBB 222'); check(p.clash().includes('BBB 222') && p.Q('[data-action="patch"]').disabled,'(one half of a trade: the plate is still on the other car)');
    const say = await p.plate(B,'AAA 111'); check(say === p.EN.stPlateOk && !p.clash().includes('222') && !p.clash().includes('111') && !p.Q('[data-action="patch"]').disabled,'Two cars of the user can trade their plates');
    const tune = (await p.prepare()).find(c=>c.src === 'phone')?.tune; check(JSON.stringify(tune) === JSON.stringify(['000000aa|p=BBB 222','000000bb|p=AAA 111']),'Prepare sends both plates'); });
  for (const bad of [undefined,null,'maybe']) await part(`3 proof ${bad}`, async() => { const p = await open(({of}) => { if (bad === undefined) delete of('buccaneer').proof; else of('buccaneer').proof = bad; of('buccaneer').trial = null; });
    await p.click('[data-action="scOpen"]'); check(p.Q('[data-action="scAdd"][data-id="buccaneer"]').querySelector('.trial') && !p.Q('[data-action="scAdd"][data-id="pulsebike"]').querySelector('.trial'),`proof ${bad}: the car says Trial`); });
  await part('4 no paint job', async() => { const none = async ok => { const p = await open(({of}) => { if (ok) of('tempesta').studio.paintsOk.push('00000000'); }); await p.add('tempesta'); await p.studio('[data-action="studioOpen"][data-id="tempesta"]','paint'); return p.A('.st-paint').find(x=>x.attrs['data-h'] === '00000000'); };
    check(!!(await none(false)).querySelector('.trial-chip') && !(await none(true)).querySelector('.trial-chip'),'No paint job says Trial, unless the engine lists it as proven'); });
  await part('5 closed card', async() => { const p = await open(({cat}) => { for (const x of cat.items) if (x.fam === 'tempesta') x.proof = 'trial'; }); await p.click('[data-action="scOpen"]');
    const b = p.Q('#vf-b-tempesta'); check(b.attrs['aria-expanded'] === 'false' && b.querySelector('.trial') && deep(b).includes('4 versions'),'A closed car with no proven version says Trial on its card');
    const q = await open(); await q.click('[data-action="scOpen"]'); check(!q.Q('#vf-b-tempesta').querySelector('.trial'),'and one with a proven version does not'); });
  await part('6 refusals', async() => { const h = createHarness(), T = h.sandbox.UI_COPY, read = f => fs.readFileSync(path.join(here,'../engine',f),'utf8');
    const codes = new Set([...read('neon_vehicles.py').matchAll(/SaveError\('(\w+)'/g)].map(m=>m[1])); for (const c of ['garage_full','spot_taken','vehicle_active']) codes.add(c);      // money.py, for cars
    const APP = {phone_not_enabled:'not_released',trial_not_allowed:'trial_not_allowed',catalog_missing:'catalog_missing'};      // engine/app.py APP_CODES
    const need = [...codes].map(c=>APP[c] || 'save_' + c).concat(['save_car_rows_changed','save_no_plate_parts','save_spot_taken']);
    const lost = Object.keys(T).flatMap(l=>need.filter(c=>!T[l].errors[c] || (l !== 'en' && T[l].errors[c] === T.en.errors[c])).map(c=>l + ':' + c)); check(need.length > 15 && !lost.length,`Every refusal of the car engine has its text in 10 languages (${lost})`); });
  await part('refusals without a text', async() => { const T = createHarness().sandbox.UI_COPY, need = ['file_too_big','pocket_refused','bad_request','completion_refused'];      // 2026-12-11: the first three showed "Something went wrong"
    const lost = Object.keys(T).flatMap(l=>need.filter(c=>!T[l].errors[c] || T[l].errors[c] === T[l].errors.internal || (l !== 'en' && T[l].errors[c] === T.en.errors[c])).map(c=>l + ':' + c)); check(Object.keys(T).length === 10 && !lost.length,`A save too big for its slot, refused pocket items and a request that is not understood have their own text in 10 languages (${lost})`); });
  await part('reworded texts 2026-12-11', async() => { const T = createHarness().sandbox.UI_COPY, L = Object.keys(T);      // review 5
    // the plate Trial line said "uses the plate of cars like it": read as another car's plate number. It names the design and the frame now.
    const pl = L.map(l=>T[l].stPlateTrialUnproven || ''), en = T.en.stPlateTrialUnproven;
    check(L.length === 10 && pl.every(Boolean) && new Set(pl).size === 10 && /text you type is kept; the plate design and frame come from similar cars/.test(en) && !/uses the plate of cars like it/.test(en),
      'The plate Trial line names the design and the frame of similar cars, in 10 languages of their own');
    check(/Rahmen/.test(T.de.stPlateTrialUnproven) && /cadre/.test(T.fr.stPlateTrialUnproven) && /marco/.test(T.es.stPlateTrialUnproven) && /moldura/.test(T['pt-BR'].stPlateTrialUnproven) && /рамка/.test(T.ru.stPlateTrialUnproven)
      && /边框/.test(T.zh.stPlateTrialUnproven) && /邊框/.test(T['zh-TW'].stPlateTrialUnproven) && /フレーム/.test(T.ja.stPlateTrialUnproven) && /테두리/.test(T.ko.stPlateTrialUnproven), 'Each language names the plate frame');
    // a save too big for its place: the words of the Save Doctor size texts, and the hint only for who picked a lot (Save Doctor raises it too)
    const big = l => T[l].errors.file_too_big;
    check(/espacio en la PS5/.test(big('es')) && !/ranura/.test(big('es')) && /ячейку PS5/.test(big('ru')) && !/слот/.test(big('ru')) && /存檔位/.test(big('zh-TW')) && !/存檔欄位/.test(big('zh-TW')) && /存档位/.test(big('zh')) && /PS5 slot/.test(big('en')) && /^If you picked many things, pick fewer\.$/.test(big('en').split('. ').at(-1)),
      'The too-big message uses the Save Doctor words for the save’s place and asks to pick fewer only of who picked a lot'); });
  await part('7 owned plate', async() => { const p = await open(({of}) => { of('emerus').studio.plate = {ok:false,why:'no_plate_parts'}; of('akane').studio.plate = {ok:true,why:null}; Object.assign(of('akane').own[0],{plateWhy:'no_plate_parts',plateTrial:false}); });
    await p.studio(A); check(p.Q('#studio-plate') && !p.Q('.st-plate-how'),'A car the user owns with plateWhy null can have its plate typed, whatever the catalog says of a new one'); await p.click('[data-action="studioDone"]');
    await p.studio(C); check(!p.Q('#studio-plate') && p.Q('.st-plate-how'),'and its own reason still closes the box'); });
  await part('8 the Lazer', async() => { const p = await open(({cat, of}) => { cat.items.push({...JSON.parse(JSON.stringify(of('pulsebike'))),id:'lazer',fam:'lazer',name:'Hauners P-996 LAZER',game:null,maker:'Hauners',cls:'military',clsData:'Military',air:'plane',search:'hauners p-996 p996 lazer aircraft plane'}); });
    await p.click('[data-action="scOpen"]'); const shown = () => p.A('.sc-opt').map(deep), say = async v => { const i = p.Q('#sc-q'); i.value = v; p.r.dispatch('input', i); await new Promise(r=>setImmediate(r)); };
    for (const w of ['lazer','LAZER','P-996','p996','p 996','jet plane'.split(' ')[1]]) { await say(w); check(shown().some(x=>x.includes('LAZER')),`"${w}" finds the P-996 Lazer`); }
    await say(''); for (const k of ['plane','military']) { await p.click(`[data-action="scCls"][data-k="${k}"]`); check(shown().some(x=>x.includes('LAZER')) && !shown().some(x=>x.includes('Pulsebike')),`The Lazer is under ${k}`); }
    const T = p.r.sandbox.UI_COPY; check(Object.keys(T).every(l=>T[l].gcAir && (l === 'en' || T[l].gcAir !== T.en.gcAir)),'The Garage card says in every language that aircraft are in the phone list'); });
  // ---- review 2 ----
  const same = (a, b) => { try { assert.deepEqual(a, b); return true; } catch { return false; } };
  await part('13 bad index', async() => { const src = fs.readFileSync(path.join(here,'app.js'),'utf8'), a = src.indexOf('  function unpackCatalog(d) {'), unpack = new Function(src.slice(a, src.indexOf('\n  }\n', a) + 4) + '; return unpackCatalog;')();
    const st = D.create('car_versions').state, cat = engineShape(copyOf(D.catalog('vehicles',0,'car_versions',st.policy))), packed = packCatalog(copyOf(cat)), k = packed.studio.sets.findIndex(s=>s.mods.length);
    const spoil = fn => { const p = copyOf(packed), hit = p.items.filter(x=>x.studio && x.studio.set === k).map(x=>x.id); fn(p); const u = unpack(p);
      return hit.length > 0 && u.items.length === cat.items.length && u.items.filter(x=>hit.includes(x.id)).every(x=>x.studio === null) && u.items.filter(x=>!hit.includes(x.id)).every(x=>same(x, cat.items.find(y=>y.id === x.id))); };
    check(k >= 0 && spoil(p=>{ for (const x of p.items) if (x.studio && x.studio.set === k) x.studio.set = 999; }),'An unknown set: those cars have no Car Studio, every other car and the list are as sent');
    check(spoil(p=>{ p.studio.sets[k].mods[0][0] = 999; }),'An unknown slot: the same');
    check(spoil(p=>{ p.studio.sets[k].mods[0][2] = [999]; }) && spoil(p=>{ p.studio.sets[k].mods[0][1] = 999; }),'An unknown option or option list: the same'); });
  await part('13 old ids', async() => { const src = fs.readFileSync(path.join(here,'app.js'),'utf8'), line = src.split('\n').find(l=>l.startsWith('  const vehId = '));
    const vehId = new Function('return ' + line.trim().replace(/^const vehId = /,'').replace(/;$/,''))(), cat = D.catalog('vehicles',0,'car_versions',D.create('car_versions').state.policy);
    check(cat.alias?.tempesta_pv3 === 'tempesta_u_valiant_tempesta' && !cat.items.some(x=>x.id === 'tempesta_pv3'),'(the demo list is merged as the engine sends it, with its alias list)');
    check(vehId('tempesta_pv3|p=QNL 1737', cat) === 'tempesta_u_valiant_tempesta' && vehId('tempesta_pv3', cat) === 'tempesta_u_valiant_tempesta' && vehId('akane|p=ABC 123', cat) === 'akane' && vehId('tempesta', null) === 'tempesta','An old id, with studio choices or not, maps through the alias list');
    const h = createHarness(), base = h.sandbox.SaveDemo;
    h.sandbox.SaveDemo = {...base, create:id => { const f = base.create(id); return id === 'car_studio' ? {...f, picks:{veh:['tempesta_pv3|p=QNL 1737']}, cars:{}} : f; }};
    h.scenario('car_studio'); await flush();
    check(deep(h.root.querySelector('#review-list')).includes('Valiant Tempesta'),'Picks by an old id (an old preload) come in as the merged car'); });
  await part('9 same name', async() => { const p = await open(({cat, of}) => { cat.items.push({...copyOf(of('tempesta_police')), id:'tempesta_pv30', name:'Valiant Tempesta', game:'Tempesta', fam:'tempesta', proof:'trial',
      police:{key:'3f0a1c22',config:30,kind:'police',slicktop:true,standout:null,roofBar:[],ps5:null,base:'tempesta'}}); });   // a police configuration with the name of a unique car
    await p.click('[data-action="scOpen"]'); if (!p.Q('#vf-a-tempesta')) await p.click('#vf-b-tempesta');
    const valiant = p.A('.vf-row').filter(r=>deep(r.querySelector('b')).includes('Valiant Tempesta'));
    check(valiant.length === 2 && deep(valiant[0]) !== deep(valiant[1]) && valiant.some(r=>deep(r).includes(p.EN.vfPoliceNoBar)),'Two versions with one name say what each one is');
    check(deep(valiant.find(r=>!deep(r).includes(p.EN.vfPoliceNoBar)).querySelector('.vf-cap')).includes(p.EN.vfPhotoNormal) && deep(valiant.find(r=>deep(r).includes(p.EN.vfPoliceNoBar)).querySelector('.vf-cap')).includes(p.EN.vfPhotoPolice),'A shared photo says whose it is: the normal car, the police car'); });
  await part('13 plate unproven', async() => { const p = await open(({of}) => { of('tempesta').studio.plate = {ok:true,why:'plate_unproven'}; }); await p.add('tempesta'); await p.studio('[data-action="studioOpen"][data-id="tempesta"]');
    check(p.Q('#studio-plate') && deep(p.Q('.st-plate-trial')).includes('No save here holds this car with a typed plate yet. The text you type is kept; the plate design and frame come from similar cars. Not tested on a PS5 yet.'),'A new car whose plate parts come from cars like it (plate_unproven): the plate tab says so, a Trial');
    const q = await open(); await q.add('tempesta'); await q.studio('[data-action="studioOpen"][data-id="tempesta"]');
    check(deep(q.Q('.st-plate-trial')).includes('Before 0.8.3'),'and another new car keeps its own line'); });
  await part('8 two of one model', async() => { const ok = ({of}) => { for (const i of ['tempesta','tempesta_u_valiant_tempesta']) Object.assign(of(i),{trial:null,flags:[],proof:'ok',locked:false}); };
    const isNew = x => (x.attrs.class || '').split(/\s+/).includes('new'), tagged = p => p.A('.sc-car').filter(isNew).map(x=>!!x.querySelector('.trial'));
    const p = await open(ok); await p.add('tempesta'); await p.add('tempesta_u_valiant_tempesta');
    check(JSON.stringify(tagged(p)) === '[true,true]','Two versions of one model in one Prepare (the engine log says sameModel): each says Trial, proven or not');
    // review 3 (D1): Review, the Trial picks line and the version list say it too
    check(rvTrials(p) === 2 && rvFoot(p).includes(p.EN.trialPicked.replace('{n}','2')),'and Review: a Trial chip on each, both counted in the Trial picks line', `${rvTrials(p)} / ${rvFoot(p)}`);
    await p.click('[data-action="scOpen"]'); if (!p.Q('#vf-x-tempesta')) await p.click('#vf-b-tempesta');
    const verTrial = (q, id) => !!q.Q('#vf-x-' + id)?.closest('.vf-row')?.querySelector('.trial');
    check(verTrial(p, 'tempesta') && verTrial(p, 'tempesta_u_valiant_tempesta'),'and the version list: both picked versions say Trial');
    const q = await open(ok); await q.add('tempesta');
    check(JSON.stringify(tagged(q)) === '[false]' && rvTrials(q) === 0 && !rvFoot(q),'one proven version alone: no Trial, in Review neither'); });
  // review 4 (page3): a proven new car with a part the Car Studio marks Trial, or with a typed plate, is a Trial in Review
  await part('R4 studio trial', async() => { const ok = ({of}) => Object.assign(of('tempesta'),{trial:null,flags:[],proof:'ok',locked:false}), T = '[data-action="studioOpen"][data-id="tempesta"]';
    const exhaust = async h => { const p = await open(ok); await p.add('tempesta'); await p.studio(T, 'body'); await p.click(`[data-action="studioMod"][data-slot="Exhaust"][data-h="${h}"]`); await p.click('[data-action="studioDone"]'); return p; };
    const p = await exhaust('5f0b0003');      // Side Exhaust: not in the engine's ok list, the Studio says Trial
    check(rvTrials(p) === 1 && rvFoot(p).includes(p.EN.trialPicked.replace('{n}','1')) && deep(rvList(p)).includes('Side Exhaust'),'A proven new car with a Trial part: Review says Trial and counts it', `${rvTrials(p)} / ${rvFoot(p)}`);
    const q = await exhaust('5f0b0002');      // Race Exhaust: in the ok list
    check(deep(rvList(q)).includes('Race Exhaust') && rvTrials(q) === 0 && !rvFoot(q),'and with a proven part it is no Trial');
    const r = await open(ok); await r.add('tempesta'); await r.plate(T, 'ABC 123');
    check(rvTrials(r) === 1 && rvFoot(r).includes(r.EN.trialPicked.replace('{n}','1')) && deep(rvList(r)).includes('ABC'),'A proven new car with a typed plate: Review says Trial and counts it', `${rvTrials(r)} / ${rvFoot(r)}`); });
  // review 3 (B1): no wheel goes on a car of the user that has none (a Boxville 0.8.8 added): no Wheels tab; Replace swaps it
  await part('5 wheel', async() => { const C2 = '[data-action="studioOpen"][data-own="000000cc"]', tabs = p => p.A('.st-tab').map(x=>x.attrs['data-tab']);
    const p = await open(({of}) => { of('akane').studio.rim = null; Object.assign(of('akane').own[0],{rim:null,rimAdd:true}); }); await p.studio(C2);
    const q = await open(({of}) => { of('akane').studio.rim = 'rim_street_002'; Object.assign(of('akane').own[0],{rim:'rim_street_002'}); }); await q.studio(C2);
    check(!tabs(p).includes('rims') && tabs(p).includes('plate') && tabs(q).includes('rims'),'A car of the user with no wheel has no Wheels tab (an old rimAdd key changes nothing), its plate tab stays; a car with a wheel has Wheels', `${tabs(p)} / ${tabs(q)}`); });
  // review 3 (B2): an owned car whose plate brings parts no save shows on it (plate_unproven) says so on its plate tab
  await part('R3 owned plate unproven', async() => { const p = await open(({of}) => { Object.assign(of('akane').own[0],{plateWhy:'plate_unproven',plateTrial:true}); }); await p.studio(C);
    check(p.Q('#studio-plate') && deep(p.Q('.st-plate-trial')).includes('No save here holds this car with a typed plate yet. The text you type is kept; the plate design and frame come from similar cars. Not tested on a PS5 yet.'),'A car of the user with plateWhy plate_unproven: the plate can be typed, a Trial, and the tab says why');
    const q = await open(); await q.studio(C); check(q.Q('#studio-plate') && !q.Q('.st-plate-trial'),'and one with plateWhy null has no Trial line'); });
  // review 3 (B3): Keep plate sends the old plate's 8 places as the save holds them (mine[].plate8), a blank first too
  await part('R3 keep 8 places', async() => { const keep = async plate8 => { const p = await open(({cat, of}) => { Object.assign(cat.mine[0],{plate:' XC 223',plate8}); of('emerus').own[0].plate = ' XC 223'; Object.assign(of('tempesta'),{trial:null,flags:[],proof:'ok',locked:false}); });
      await p.click('[data-action="rpOpen"][data-g="91"]'); if (!p.Q('#vf-a-tempesta')) await p.click('#vf-b-tempesta'); await p.click('#vf-a-tempesta');
      const on = !!p.Q('#rp-keep'); if (on) await p.click('#rp-keep'); await p.click('[data-action="rpDone"]');
      return [on, (await p.prepare()).find(c=>c.src === 'phone')?.pick]; };
    const [on, pick] = await keep(' XC 223 ');
    check(on && JSON.stringify(pick) === JSON.stringify(['tempesta|p= XC 223 ']),'Keep plate sends the old plate\'s 8 places, a blank first too', JSON.stringify(pick));
    const [on2, pick2] = await keep(undefined);      // an older engine sends no plate8: the plate as before
    check(on2 && JSON.stringify(pick2) === JSON.stringify(['tempesta|p=XC 223']),'without plate8 the plate goes as before', JSON.stringify(pick2)); });
  check(!all.length, 'Review of the car pages:\n  ' + all.join('\n  '));
}
// 2026-12-10 (the owner: "we have duplicated cars in our tool, same pictures ... we don't need duplicated things"): one card
// per car with its versions, labels from proof, the Car Studio's groups, the plate field, and picks that end with their save
async function carFamilyChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const h = createHarness(), EN = h.sandbox.UI_COPY.en, Q = s => h.root.querySelector(s), A = s => h.root.querySelectorAll(s), id = x => h.doc.getElementById(x);
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const rows = () => A('.vf-row'), row = name => rows().find(r=>deep(r.querySelector('.vf-text')).includes(name));
  const type = (sel, v) => { const i = Q(sel); i.value = v; h.dispatch('input', i); };
  const num = s => Number((/\d+/.exec(s) || [])[0]);
  h.scenario('car_versions'); await flush();
  // --- one card per car ---
  const cards = A('.sc-opt'), titles = cards.map(c=>deep(c.querySelector('b')).trim());
  check(cards.length > 10 && new Set(titles).size === titles.length,`Add a car: every car has one card, no name twice (${titles.length})`);
  const tem = id('vf-b-tempesta');
  check(tem && tem.attrs['aria-expanded'] === 'true' && deep(tem).includes('4 versions') && deep(id('vf-b-sabre')).includes('2 versions') && id('vf-b-sabre').attrs['aria-expanded'] === 'false','Versions of one model sit under one card with how many there are (with fam, and by the id without it)');
  // review 2: the engine merges the police Valiant Tempesta (tempesta_pv3) into the unique car (alias): the demo, as it, has 4
  check(rows().length === 4 && id('vf-p-tempesta') && tem.attrs['aria-controls'] === 'vf-p-tempesta','The open car lists its 4 versions, tied to its card for screen readers');
  check(deep(row('Valiant Tempesta')).includes('Blue and white racing stripes.') && deep(row('Valiant Tempesta')).includes('#1f5fd6'),'A version says what is special about it and its colour');
  const valiant = rows().filter(r=>deep(r.querySelector('b')).includes('Valiant Tempesta'));
  // two versions with one name and a shared police photo: carReviewChecks '9 same name' (a list that has them)
  check(valiant.length === 1 && deep(valiant[0].querySelector('.vf-cap')).includes(EN.vfPhotoNormal),'The merged Valiant Tempesta is there once, and its shared photo says it is the normal car');
  check(!row('Street King Tempesta').querySelector('.vf-cap') && !row(EN.vfNormal).querySelector('.vf-cap'),'A photo of its own (a standout car, the normal car) has no such line');
  check(rows().every(r=>r.querySelectorAll('button').length === 1),'Every version has one button');
  // --- labels ---
  check(!row(EN.vfNormal).querySelector('.trial') && valiant.every(r=>r.querySelector('.trial')),'Proven: no label; not proven: Trial');
  const king = row('Street King Tempesta');
  check(king.querySelector('.vf-crash') && deep(king).includes(EN.vfCrash) && !king.querySelector('[data-action="scAdd"]') && king.querySelector('[data-action="vfSure"]'),'A car that can crash the game: a warning, and no one-tap Add');
  { const forged = row(EN.vfNormal), b = forged.querySelector('[data-action="scAdd"]'), was = b.attrs['data-id']; b.attrs['data-id'] = 'tempesta_so_0badc0de'; h.dispatch('click', b); await flush();
    check(Q('.vf-ask') && !A('[data-action="scRemove"]').length && was === 'tempesta','A forged one-tap Add of it only asks'); }
  h.click('.vf-ask [data-action="vfSure"]'); await flush(); check(!Q('.vf-ask'),'Cancel closes the question');
  h.dispatch('click', row('Street King Tempesta').querySelector('[data-action="vfSure"]')); await flush();
  check(deep(Q('.vf-ask')).includes(EN.vfCrashWhy) && Q('.vf-ask').attrs.role === 'alert','The question says why');
  h.click('.vf-ask [data-sure="1"]'); await flush();
  check(deep(row('Street King Tempesta')).includes(EN.vfPicked),'Add anyway adds it');
  // the 0.8.9 engine refuses only the very same version twice: another version of the model still goes in beside it
  check(!Q('.vf-one') && A('.vf-row').filter(r=>r.querySelector('[data-action="scAdd"]')).length === 3 && !row('Street King Tempesta').querySelector('[data-action="scAdd"]'),'A picked version leaves the other versions of its car open, and cannot be added twice itself');
  h.dispatch('click', row('Street King Tempesta').querySelector('[data-action="scRemove"]')); await flush();
  check(deep(row('Street King Tempesta')).includes(EN.vfPicked) === false,'Remove takes it back');
  h.click('#vf-b-brokencar'); await flush();
  check(rows().length === 1 && rows()[0].querySelector('.vf-crash') && !rows()[0].querySelector('[data-action="scAdd"]'),'A single car that can crash the game opens too, instead of going in by one tap');
  h.click('#vf-b-brokencar'); await flush(); check(!rows().length,'Pressing the open card closes it');
  h.click('#vf-b-emerus'); await flush();
  check(deep(row(EN.vfNormal)).includes(EN.vfOwned) && !row(EN.vfNormal).querySelector('button') && !row('Black Widow Emerus').querySelector('.trial') && row('Golden Emerus').querySelector('.trial') && !row('Golden Emerus').querySelector('.vf-cap'),'The version in the save says so and has no button; its other versions can come in');
  // --- class chips and counts ---
  const chip = k => A('[data-action="scCls"]').find(c=>c.attrs['data-k'] === k);
  check(num(deep(chip('all').querySelector('small'))) === A('.sc-opt').length,'The All chip counts cars, not versions');
  const all = A('.sc-opt').length; check(deep(Q('.vf-sum')).includes(`Cars: ${all}`) && num(deep(Q('.vf-sum')).split('Versions:')[1]) > all,'The line over the list says cars and versions separately');
  const ks = A('[data-action="scCls"]').map(c=>c.attrs['data-k']);
  for (const k of ks) { const n = num(deep(chip(k).querySelector('small'))); h.dispatch('click', chip(k)); await flush(); check(A('.sc-opt').length === n,`Class ${k}: its chip counts the cards it shows`); }
  h.dispatch('click', chip('police')); await flush(); check(id('vf-b-tempesta') && /tempesta_police/.test(id('vf-b-tempesta').querySelector('image')?.attrs.href || ''),'Under Police the car shows its police photo');
  h.dispatch('click', chip('all')); await flush();
  // --- search ---
  type('#sc-q','night sabre'); await flush();
  check(A('.sc-opt').length === 1 && id('vf-b-sabre').attrs['aria-expanded'] === 'true' && deep(id('vf-b-sabre')).includes('Night Sabre') && deep(rows()[0]).includes('Night Sabre') && cls(rows()[0]).includes('hit'),'Search by a version’s own name opens its car, the version first');
  type('#sc-q','zzzz'); await flush(); check(!A('.sc-opt').length && deep(Q('#sc-pick-list')).includes(EN.catNone),'A search with no hit says so');
  type('#sc-q',''); await flush();
  h.dispatch('click', id('vf-b-sabre').attrs['aria-expanded'] === 'true' ? chip('all') : id('vf-b-sabre')); await flush();
  h.click('#vf-a-sabre_u_night_sabre'); await flush();
  check(deep(Q('#review-list')).includes('Night Sabre'),'Add puts that very version in Review');
  // --- every language: the row and the studio have their own words ---
  for (const lang of ['zh','zh-TW','ja','ko','es','pt-BR','de','fr','ru']) { const C = h.sandbox.UI_COPY[lang];
    check(['vfNormal','vfPhotoNormal','vfCrashWhy','vfOne','stNow','stPreview','stPlateBad','stPlateUsed','stKeepPlate','stRide'].every(k=>C[k] && C[k] !== EN[k]) && Object.keys(EN.stPlateWhy).every(k=>C.stPlateWhy[k] && C.stPlateWhy[k] !== EN.stPlateWhy[k]),`${lang}: the versions, the studio and the plate reasons are translated`); }
  // --- the Swap list: the same cards ---
  h.scenario('car_versions'); await flush(); h.click('[data-action="scClose"]'); await flush();
  const plateCar = 'SUN 123';
  { const c = A('.sc-card').find(x=>/SUN +123/.test(deep(x))) || A('.sc-car').find(x=>/SUN +123/.test(deep(x))), b = c?.querySelector('[data-action="rpOpen"]'); check(b,'(a car with the plate SUN 123 can be swapped)'); h.dispatch('click', b); await flush(); }
  check(Q('.rp-grid #vf-b-tempesta') && !rows().length && new Set(A('.rp-pick').map(c=>deep(c.querySelector('.pic-name')))).size === A('.rp-pick').length,'Swap: one card per car there too');
  h.click('#vf-b-tempesta'); await flush();
  check(rows().length === 4 && rows().filter(r=>r.querySelector('[data-action="rpIn"]')).length === 3,'Swap: the versions open inside, a Swap button each, none on the one that can crash');
  h.click('#vf-a-tempesta'); await flush();
  check(Q('#rp-keep') && deep(Q('#rp-keep')).includes(EN.stKeepPlate) && deep(Q('#rp-keep')).includes(plateCar) && Q('#rp-keep').attrs['aria-pressed'] === 'false','Swap offers Keep the old plate');
  h.click('#rp-keep'); await flush(); check(Q('#rp-keep').attrs['aria-pressed'] === 'true','and it can be turned on');
  h.click('[data-action="rpDone"]'); await flush();
  check(A('.sc-to').some(x=>deep(x).includes(plateCar)) && !Q('.sc-cut') && !(id('cat-error') && deep(id('cat-error')).includes(plateCar)),'The old plate on the new car is no clash: its old car leaves');
  // --- Car Studio: groups, proof, as it is now ---
  h.scenario('car_studio'); await flush();
  const tabs = A('.st-tab'), tab = async k => { h.click(`[data-action="studioTab"][data-tab="${k}"]`); await flush(); };
  check(tabs.map(x=>x.attrs['data-tab']).join() === 'body,paint,rims,perf,plate,ride' && tabs.map(x=>deep(x).trim()).join() === [EN.stBody,EN.stPaint,EN.stWheels,EN.stPerf,EN.stPlate,EN.stRide].join(),'Car Studio: Body, Paint and finish, Wheels, Performance, Plate, Ride height');
  const slot = n => A('.st-slot').find(s=>s.attrs['data-slot-name'] === n), mods = n => slot(n).querySelectorAll('.st-mod');
  check(mods('Exhaust').length === 3 && deep(mods('Exhaust')[0]).includes(EN.stNow) && deep(mods('Exhaust')[0]).includes('Tuner Exhaust'),'A slot starts with As it is now and names that part, not listed twice');
  check(!mods('Exhaust')[1].querySelector('.trial-chip') && mods('Exhaust')[2].querySelector('.trial-chip') && mods('Exhaust')[2].attrs['aria-pressed'] === 'true','A part in ok has no label, any other part says Trial');
  h.dispatch('click', mods('Exhaust')[0]); await flush(); check(mods('Exhaust')[0].attrs['aria-pressed'] === 'true' && mods('Exhaust')[2].attrs['aria-pressed'] === 'false','As it is now takes the pick back');
  await tab('ride'); check(deep(slot('suspension')).includes('Lowered, step 2') && deep(slot('suspension')).includes('Raised, step 1') && deep(mods('suspension')[0]).includes(EN.stNow),'Ride height reads Lowered / Raised with its step');
  await tab('paint'); check(deep(slot('respray_ext_1')).includes('Body finish') && slot('respray_ext_1').querySelector('h3').querySelector('.trial-chip') && deep(Q('.st-preview')).includes(EN.stPreview) && deep(Q('.st-cols-note')).includes('not saved'),'Paint: the engine’s label, Trial once when no part is proven, and the colour is only a preview');
  check(A('.st-paint').length === 4 && deep(A('.st-paint')[0]).includes(EN.stNow) && A('.st-paint').some(x=>deep(x).includes('Night Flames') && !x.querySelector('.trial-chip')) && A('.st-paint').filter(x=>x.querySelector('.trial-chip')).map(x=>x.attrs['data-h']).join() === '00000000,a1b2c303','Paint jobs: the game’s own names, Trial only on the ones that are not proven');
  await tab('perf'); check(slot('engine') && deep(slot('engine')).includes('Race engine') && !slot('engine').querySelector('.trial-chip'),'Performance has the engine');
  await tab('rims'); check(slot('wheel_rim_size') && deep(slot('wheel_rim_size')).includes('Rim size'),'Wheels has the rim size');
  // --- plates ---
  await tab('plate'); const box = () => Q('#studio-plate'), msg = () => id('st-plate-msg');
  check(box().attrs.maxlength === '8' && slot('plate_front_rear') && msg().attrs.role === 'status' && deep(msg()).includes(EN.stPlateRandom),'Plate: 8 places, its design under it, and empty means a random plate');
  type('#studio-plate','ab-c 12é3'); check(box().value === 'ABC 123' && msg().textContent === EN.stPlateOk && box().attrs['aria-invalid'] === 'false','Only A to Z, 0 to 9 and space stay, live, in capitals');
  for (const v of ['N9C  T4M','QNL 1737','VBFIGHTR','AB CDE','2F 2F','NZTEST','PARTYGR']) { type('#studio-plate', v); check(box().value === v && cls(msg()).includes('ok'),`Plate ${v}: fits`); }
  type('#studio-plate','VBFIGHTR'); check(msg().textContent.includes(EN.stPlateEmblem),'A full plate says the emblem can cover two places');
  // review 3 (D2): the emblem line goes by the laid-out 8 places, not by the length typed
  type('#studio-plate','ABCDE'); check(msg().textContent.includes(EN.stPlateEmblem),'One piece of 5 reaches places 4 and 5: the emblem line too');
  type('#studio-plate','AB CDE'); check(msg().textContent === EN.stPlateOk,'Two pieces either side of the emblem: no emblem line');
  for (const v of ['BOB RU','A B C']) { type('#studio-plate', v); check(msg().textContent === EN.stPlateBad && box().attrs['aria-invalid'] === 'true',`Plate ${v}: says it does not fit`); }
  h.click('[data-action="studioDone"]'); await flush(); check(Q('.studio') && box() && box().value === 'A B C','Done keeps the studio open on a plate that does not fit: it never vanishes');
  type('#studio-plate','HRP RB9'); check(deep(msg()).includes('HRP RB9') && cls(msg()).includes('bad'),'A plate another car has says which car, while typing');
  h.scenario('car_plate'); await flush(); check(cls(msg()).includes('bad'),'(the plate scene opens on the taken plate)');
  h.click('[data-action="studioDone"]'); await flush();
  check(deep(id('cat-error')).includes('HRP RB9') && Q('[data-action="patch"]').disabled && deep(Q('#veh-scooter')).includes('HRP RB9'),'Before Prepare a taken plate is shown with its car, and Prepare waits');
  h.click('[data-action="studioOpen"][data-id="tempesta"]'); await flush(); await tab('plate'); type('#studio-plate','NEW 777'); h.click('[data-action="studioDone"]'); await flush();
  check(!Q('[data-action="patch"]').disabled && !(id('cat-error') && deep(id('cat-error')).includes('HRP RB9')),'Another plate opens Prepare again');
  // a car that takes no typed plate: one sentence, no box
  h.click('[data-action="scOpen"]'); await flush(); h.click('#vf-b-sabre'); await flush(); h.click('#vf-a-sabre'); await flush(); if (Q('[data-action="scClose"]')) h.click('[data-action="scClose"]'); await flush();
  h.click('[data-action="studioOpen"][data-id="sabre"]'); await flush(); await tab('plate');
  check(!box() && deep(Q('.st-plate-how')).includes(EN.stPlateNo) && deep(Q('.st-plate-how')).includes(EN.stPlateWhy.other),'A car that takes no typed plate has no plate box and one sentence why');
  // --- picks end with their save (C-review bug 11) ---
  { const D = h.sandbox.SaveDemo, sent = [], fx = D.create('car_plate'), st = JSON.parse(JSON.stringify(fx.state)), cat = D.catalog('vehicles',0,'car_plate',st.policy);
    let now = st; const r = createHarness(false); await flush();
    r.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { sent.push(url); return {ok:true,json:async()=>JSON.parse(JSON.stringify(url === '/api/catalog' ? cat : {}))}; } return {ok:true,json:async()=>JSON.parse(JSON.stringify(now))}; };
    const poll = async() => { await r.timeouts.pop().fn(); await flush(); await flush(); };
    await poll(); r.click('[data-action="edCat"][data-cat="vehicles"]'); await flush(); r.click('[data-action="scOpen"]'); await flush(); r.click('#vf-b-tempesta'); await flush(); r.click('#vf-a-tempesta'); await flush(); r.click('[data-action="scClose"]'); await flush();
    const studioPlate = async() => { r.click('[data-action="studioOpen"][data-id="tempesta"]'); await flush(); r.click('[data-action="studioTab"][data-tab="plate"]'); await flush(); return r.root.querySelector('#studio-plate'); };
    let b = await studioPlate(); b.value = 'OLD 111'; r.dispatch('input', b); r.click('[data-action="studioDone"]'); await flush();
    check((await studioPlate()).value === 'OLD 111','(the build keeps its plate on the same save)'); r.click('[data-action="studioDone"]'); await flush();
    now = JSON.parse(JSON.stringify(st)); now.slots[0].file += 'X'; if (now.job) now.job.id = (now.job.id || 0) + 1; await poll(); await poll();
    if (!r.root.querySelector('[data-action="scOpen"]')) { r.click('[data-action="edCat"][data-cat="vehicles"]'); await flush(); }
    check(!r.root.querySelector('[data-action="studioOpen"][data-id="tempesta"]'),'(another save: the picks are gone)');
    r.click('[data-action="scOpen"]'); await flush(); if (!r.root.querySelector('#vf-a-tempesta')) { r.click('#vf-b-tempesta'); await flush(); } r.click('#vf-a-tempesta'); await flush(); r.click('[data-action="scClose"]'); await flush();
    check((await studioPlate()).value === '','A new car’s studio choices end with the save they were made for'); }
  await carReviewChecks();
  console.log('PASS: one card per car (versions, search, class chips and counts, shared photos named, Trial from proof, crash cars ask first, several versions of a car in one upload), the Swap list with Keep the old plate, Car Studio groups with As it is now and Lowered / Raised, the 8-place plate field with live reasons, a taken plate stops Prepare, and studio choices end with their save.');
}
async function explorePackChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const XP = ['uniquecars','stunts','waink','activities','fishing','explore'];
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const h = createHarness(), EN = h.sandbox.UI_COPY.en;
  h.scenario('edit');
  const pane = () => h.doc.getElementById('ecat-pane-trophies'), grp = () => h.doc.getElementById('xpack-trophies');
  const feat = id => h.root.querySelector(`[data-feature="${id}"]`), pressed = id => feat(id)?.attrs['aria-pressed'] === 'true';
  const reviewText = () => deep(h.doc.getElementById('review-list'));
  check(grp() && pane().querySelector('#xpack-trophies') && deep(grp()).includes('Exploration pack · Trial') && deep(grp()).includes('Added by Whiteshark (community). New: keep a backup of your save.'),'Exploration pack: its own titled group in Trophies & Map, with its line');
  check(XP.every(id=>grp().querySelector(`[data-feature="${id}"]`) && grp().querySelector(`[data-feature="${id}"]`).querySelector('.trial-chip')),'Exploration pack: all six cards in the group, each with a Trial chip');
  check(['map','collect','trophies','gangops','cheats'].every(id=>!grp().querySelector(`[data-feature="${id}"]`)) && XP.every(id=>!pane().querySelector('.ecat-feats').querySelector(`[data-feature="${id}"]`)) && pane().querySelectorAll('.xpack').length === 1,'Exploration pack: not mixed in with the other Trophies & Map cards');
  check(XP.every(id=>!('disabled' in feat(id).attrs)) && !pressed('waink'),'Exploration pack: an unlocked save can turn every card on');
  check(deep(feat('uniquecars')).includes('11 of 281 unique cars discovered now → all 281') && deep(feat('stunts')).includes('120 of 397 stunts done now → all, with their map marks. No made-up records.') && deep(feat('waink')).includes('28 of 146 scans found now → all, with the map'),'Exploration pack: unique cars, stunts and WAiNK say what they do');
  check(deep(feat('activities')).includes('Races 12/30 · Race challenges 3/10 · Ranges 10/42 · Drones 5/42 → all. The game then gives trophies that cannot be taken back. · 2 shooting ranges were never opened in the game: open them once, then turn this on again'),'Exploration pack: races, ranges & drones list their lines and the ranges never opened');
  check(deep(feat('fishing')).includes('4 of 35 fish have a largest catch now → all. The weights are made up') && deep(feat('explore')).includes('Does all of these in one click, plus animals, weapons, vehicles and shops on the map.') && !deep(feat('explore')).includes('WAiNK stays locked'),'Exploration pack: fishing log and Explore everything say what they do');
  // the trophy question: refused, the card stays off; yes, it turns on
  let asked = [];
  h.sandbox.confirm = m=>{ asked.push(m); return false; };
  h.click('[data-action="toggleFeature"][data-feature="activities"]');
  check(asked.length === 1 && asked[0].startsWith('Races, ranges & drones (Trial): when the game loads this save') && asked[0].includes('"Earn Cash, Not Kudos", "Top Fun", "The Shootist"') && asked[0].includes('A trophy cannot be taken back') && !pressed('activities') && !reviewText().includes('Races, ranges & drones'),'Races, ranges & drones: asks first; refused, it stays off');
  h.click('[data-action="toggleFeature"][data-feature="explore"]');
  check(asked.length === 2 && asked[1].startsWith('Explore everything (Trial) also completes races, ranges and drones: when the game loads this save') && !pressed('explore'),'Explore everything: asks first too; refused, it stays off');
  h.click('[data-action="toggleFeature"][data-feature="uniquecars"]');
  check(asked.length === 2 && pressed('uniquecars') && reviewText().includes('Unique cars discovered') && reviewText().includes('· trial') && /11 →\s+281/.test(reviewText()),'Unique cars: no question; on, the Review lists it with its trial tag (11 → 281)');
  h.sandbox.confirm = m=>{ asked.push(m); return true; };
  h.click('[data-action="toggleFeature"][data-feature="activities"]');
  check(asked.length === 3 && pressed('activities') && reviewText().includes('Races, ranges & drones') && reviewText().includes('completed'),'Races, ranges & drones: yes turns it on and the Review lists it');
  h.click('[data-action="toggleFeature"][data-feature="activities"]');
  check(asked.length === 3 && !pressed('activities'),'Races, ranges & drones: turning it off asks nothing');
  h.click('[data-action="toggleFeature"][data-feature="uniquecars"]');
  h.sandbox.confirm = ()=>true;
  // Max everything: all six stay off
  h.click('[data-action="maxEverything"]'); await flush();
  check(pressed('money') && XP.every(id=>feat(id) && !pressed(id)) && !/Unique cars discovered|All stunts completed|WAiNK scans|Races, ranges & drones|Fishing log|Explore everything/.test(reviewText()),'Max everything: all six Exploration pack Trials stay off');
  // a save where WAiNK is locked: the card shows, disabled, with the reason; nothing turns it on
  h.scenario('edit');
  h.click('[data-action="ddToggle"][data-dd="save"]');
  h.click('[data-action="pickSlot"][data-value="sdimg_SAVEDATASARC0002"]');
  check(grp() && feat('waink') && 'disabled' in feat('waink').attrs && feat('waink').querySelector('.trial-chip') && deep(feat('waink')).includes('Locked for safety: finish the story (100%) and collect Wyman’s 5 cars first'),'A locked WAiNK card is shown, disabled, with the reason');
  check(deep(feat('explore')).includes('WAiNK stays locked until the story is done.') && deep(feat('uniquecars')).includes('All unique cars are listed → fixes the Standout page counts') && deep(feat('fishing')).includes('Already full in this save'),'Locked save: Explore everything says WAiNK stays locked; unique cars fixes the page counts; a full fishing log says so');
  // 2026-12-10: All collectibles on such a save: Wyman's cars and the WAiNK scans are left for the game, and the card says so
  check(feat('collect') && deep(feat('collect')).includes('120 of 1,468 found now') && deep(feat('collect')).includes('139 left for the game to keep missions safe: Wyman’s 5 cars and 134 WAiNK scans, locked until you finish the story (100%) and collect Wyman’s 5 cars') && !deep(feat('collect')).includes('checklist lines to 100%'),'All collectibles with the scan gate closed: the card says what is left for the game');
  // 2026-12-11 (review): the card also says that the checklist lines wait for the game, and the row in the list names what is left
  check(deep(feat('collect')).includes('collect Wyman’s 5 cars. The checklist lines fill up when the game gives these'),'All collectibles with something left: the card says the checklist lines fill up when the game gives these');
  { const rowsText = [...h.root.querySelectorAll('.money-row')].map(deep).join('\n');
    check(rowsText.includes('1,468 can be found here, 139 more are left for the game (the game lists 1,609; one is listed twice)'),'The Collectibles row says how many the editor can add and how many are left for the game'); }
  { // every case of that sentence, on the page's own function (taken from app.js as it is)
    const src = (fs.readFileSync(path.join(here,'app.js'),'utf8').match(/\n  function collectLeft\(r\) \{[\s\S]*?\n  \}\n/) || [''])[0];
    check(src.length > 200,'app.js has collectLeft');
    const left = vm.runInNewContext('(' + src.trim() + ')',{money:n=>Number(n).toLocaleString('en-US'),Number,Math});
    const safe = ' left for the game to keep missions safe: ';
    check(left({value:4,max:1457,held:150,heldScans:145,waiting:['story','wyman']}) === '150' + safe + 'Wyman’s 5 cars and 145 WAiNK scans, locked until you finish the story (100%) and collect Wyman’s 5 cars','collectLeft: story not done, cars not collected');
    check(left({held:146,heldScans:146,waiting:['story']}) === '146' + safe + '146 WAiNK scans, locked until you finish the story (100%)','collectLeft: only the story is missing: scans only, no word about Wyman’s cars');
    check(left({held:139,heldScans:136,waiting:['wyman']}) === '139' + safe + '3 of Wyman’s cars and 136 WAiNK scans, locked until you collect Wyman’s 5 cars','collectLeft: story done, 3 cars missing');
    check(left({held:2,heldScans:0,waiting:['wyman']}) === '2' + safe + '2 of Wyman’s cars','collectLeft: every scan found already: only the cars are named');
    check(left({held:1151,heldScans:1146,waiting:[]}) === '1,151' + safe + 'Wyman’s 5 cars and 1,146 WAiNK scans, locked because the story state of this save could not be read','collectLeft: a gate that could not be read gives no made-up reason');
    check(left({held:173,heldScans:145,heldShells:15,heldWatches:8,waiting:['story','wyman']}) === '173' + safe + 'Wyman’s 5 cars, 15 wrecks for Wyman’s cars, 8 watches in gang hideouts you have not cleared and 145 WAiNK scans, locked until you finish the story (100%) and collect Wyman’s 5 cars' && left({held:1,heldScans:0,heldShells:0,heldWatches:1,waiting:[]}) === '1' + safe + '1 watch in gang hideouts you have not cleared','collectLeft: the wrecks of Wyman’s cars and the hideout watches are named');
    check(left({held:150,waiting:['story']}) === '150 left for the game to keep missions safe (Wyman’s cars and locked WAiNK scans)' && left({held:0,heldScans:0}) === '' && left({}) === '' && left({held:3,heldScans:99,waiting:[]}).startsWith('3' + safe + '3 WAiNK scans'),'collectLeft: a row without heldScans, nothing held, and a heldScans above held');
  }
  feat('waink').disabled = false; h.click('[data-action="toggleFeature"][data-feature="waink"]');
  check(!pressed('waink') && !reviewText().includes('WAiNK scans'),'A locked WAiNK card stays off even if a click gets through');
  h.click('[data-action="maxEverything"]'); await flush();
  check(!pressed('waink') && 'disabled' in feat('waink').attrs,'Max everything never turns a locked WAiNK card on');
  // the error codes the engine sends when one of these refuses: their own text in every language, back to the editor
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) { const T = h.sandbox.UI_COPY[lang];
    check(['save_explore_locked','save_explore_layout','save_explore_verify_failed','save_explore_failed'].every(k=>typeof T.errors[k] === 'string' && T.errors[k].trim() && (lang === 'en' || T.errors[k] !== EN.errors[k])),`${lang}: the Exploration pack error texts are there and translated`); }
  check(EN.errors.save_explore_locked === 'WAiNK scans are locked for this save: finish the story and collect Wyman’s 5 cars first. Nothing was changed.' && EN.errors.save_explore_failed === 'A Trial feature could not be applied to this save. Nothing was changed.','Exploration pack error texts in English, as written');
  // About & credits names Whiteshark
  h.scenario('about');
  { const a = deep(h.root.querySelector('.main-card')); check(a.includes('Exploration pack (Trial)') && a.includes('written by Whiteshark (github.com/whiteshark-1975), GPL-3.0, and adapted for this editor (engine/contrib)'),'About & credits names Whiteshark for the Exploration pack'); }
  // real transport (memory only): Prepare sends Unique cars as the usual 0 -> 1 row change
  const real = createHarness(false); await flush();
  const posts = [], server = real.sandbox.SaveDemo.create('edit').state;
  real.sandbox.fetch = async(url,options = {})=>{
    if (options.method === 'POST') { posts.push({url,body:JSON.parse(options.body || '{}')}); return {ok:true,json:async()=>url === '/api/patch' ? {job:server.job?.id || 'j-x'} : {}}; }
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
  };
  await real.timeouts.pop().fn();
  real.click('[data-action="toggleFeature"][data-feature="uniquecars"]');
  real.click('[data-action="patch"]'); await flush();
  { const patch = posts.find(p=>p.url === '/api/patch'), ch = patch && patch.body.changes.find(c=>c.src === 'uniquecars');
    check(ch && ch.inv === 0 && ch.idx === 0 && ch.value === 0 && ch.newValue === 1 && Object.keys(ch).sort().join() === 'idx,inv,newValue,src,value','Prepare sends {src: uniquecars, inv: 0, idx: 0, value: 0, newValue: 1}');
    check(patch.body.changes.length === 1,'Unique cars alone: only its change goes'); }
  console.log('PASS: 2026-12-10 Exploration pack (Trial, Whiteshark): own group in Trophies & Map, six cards, locked WAiNK, trophy question, Max everything leaves them off, Review, the 0 -> 1 change, errors, About & credits.');
}
// 2026-12-10 the Outfit studio's real 3D body (ui/stage3d.js, Save Garage's models; the owner: "i want real lucia and jason
// body"). A stand-in Stage3D (the real one needs WebGL and the network): it counts what the page asks of it. Users' build:
// the first time no stage and no request, a big button; after the click the stage mounts and gets the look; the owner build
// mounts at once; a failure brings back the portrait card with Try again, the piece board stays.
async function stage3dStudioChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const LANGS = ['en','zh','zh-TW','ja','ko','es','pt-BR','de','fr','ru'];
  const KEY = 'astra.stage3d.on';
  const make = (scene, stored) => {
    const storage = new Map(stored == null ? [] : [[KEY, stored]]), h = createHarness(true, storage), sb = h.sandbox;
    new vm.Script(fs.readFileSync(path.join(here,'stage3d.locales.js'),'utf8'),{filename:'stage3d.locales.js'}).runInContext(sb);
    for (const f of ['outfit-stage.js','outfit-studio.js']) new vm.Script(fs.readFileSync(path.join(here,f),'utf8'),{filename:f}).runInContext(sb);
    h.doc.createElement = tag=>new Element(tag, {}, h.doc);
    const log = {creates:0, mounts:0, looks:[], thumbs:0, disposed:0, opts:null, fail:null, missing:null};
    sb.Stage3D = {
      enabled:()=>storage.get(KEY) === '1', choice:()=>storage.get(KEY) === '1' ? true : storage.get(KEY) === '0' ? false : null,
      setEnabled:on=>storage.set(KEY, on ? '1' : '0'), words:()=>sb.STAGE3D_COPY.en, thumb:()=>{ log.thumbs++; return Promise.reject(new Error('none')); }, thumbImg:()=>'',
      thumbCancel:()=>{ log.cancels = (log.cancels || 0) + 1; }, thumbClose:()=>{ log.closes = (log.closes || 0) + 1; },
      create(opts) { log.creates++; log.opts = opts; const subs = {};
        return {on(n, fn) { (subs[n] ||= []).push(fn); return this; }, mount() { log.mounts++; return this; }, dispose() { log.disposed++; },
          setLook(who, pieces) { log.looks.push([who, pieces.map(p=>p.item)]);
            setImmediate(()=>log.fail ? (subs.failed || []).forEach(fn=>fn({reason:log.fail})) : (subs.ready || []).forEach(fn=>fn({missing:log.missing ? [{item:log.missing}] : []})));
            return Promise.resolve({ok:!log.fail}); }}; }};
    h.scenario(scene); h.click('[data-action="edCat"][data-cat="clothing"]');
    return {h, sb, log, storage};
  };
  const open = async h => { h.click('[data-action="ostOpen"]'); await flush(); await flush(); await flush(); };
  const copy = (()=>{ const c = {}; const box = {window:c}; vm.runInNewContext(fs.readFileSync(path.join(here,'stage3d.locales.js'),'utf8'), box); return c.STAGE3D_COPY; })();
  check(LANGS.every(l=>copy[l] && ['show','retry','askNote','missingList','switchLabel','failed'].every(k=>typeof copy[l][k] === 'string' && copy[l][k]) && copy[l].askNote.includes('savegarage.dev') && copy[l].askNote.includes('NotHGM') && copy[l].show.includes('{who}')),
    '3D body: the card\'s texts are there in all 10 languages, and the first-time note says the models come from savegarage.dev (Save Garage by NotHGM)');
  // 2026-12-11 review: the switch and the first-time note also say what savegarage.dev sees (the internet address and which pieces)
  check(LANGS.every(l=>['askNote','switchNote'].every(k=>copy[l][k].split('savegarage.dev').length === 3)) && copy.en.askNote.endsWith(' savegarage.dev sees your internet address and which pieces you look at, nothing else about you or your save.'),
    '3D body: in all 10 languages the switch and the first-time note say what savegarage.dev sees: the internet address and which pieces, nothing else');
  { const html = fs.readFileSync(path.join(here,'index.html'),'utf8'), js = fs.readFileSync(path.join(here,'outfit-studio.js'),'utf8');
    check(/<script defer src="stage3d\.locales\.js"><\/script>\s*<script defer src="stage3d\.js"><\/script>/.test(html) && html.indexOf('stage3d.js') < html.indexOf('outfit-studio.js') && !/type="module"/.test(html),'3D body: index.html loads stage3d.js as a classic deferred script, before the studio, and no module before it');
    check((js.match(/const USERS_3D = '(ask|on)';/g) || []).length === 1,'3D body: the users\' default is one constant, \'ask\' or \'on\''); }

  // users' build, first time: no stage, no request, the portrait card with the big button beside the piece board
  { const {h, log} = make('edit', null), n0 = h.fetches.length; await open(h);
    const Q = s=>h.root.querySelector(s), card = Q('.ost-3d-card'), go = Q('[data-action="ost3d"][data-go="1"]');
    check(card && card.querySelector('.who-face') && go && deep(go).includes('Show Lucia in 3D') && deep(card).includes('savegarage.dev') && h.root.querySelectorAll('.ost-call').length === 8 && !Q('.ost-svg'),
      '3D body, users\' build first time: the portrait card says the models come from savegarage.dev, with one big "Show Lucia in 3D" button, beside the piece board; no drawn body');
    check(log.creates === 0 && log.thumbs === 0 && !Q('#ost-stage-host') && h.fetches.length === n0,'3D body, users\' build first time: no stage and no request');
    // the click: on for good, the stage mounts and gets the look
    h.dispatch('click', go); await flush(); await flush();
    const S = h.sandbox.OutfitStudio._state, D = h.sandbox.SaveDemoOutfitStudio(0), want = S.look[0].map(x=>D.models.flatMap(m=>m.v).find(v=>v.id === x.id)?.item3d || x.id);
    check(log.creates === 1 && log.mounts === 1 && Q('#ost-stage-host') && !Q('.ost-3d-card') && log.opts?.tier === 'face' && JSON.stringify(log.looks.at(-1)) === JSON.stringify(['lucia', want]) && h.storage.get(KEY) === '1',
      '3D body: one click turns it on for good; the stage mounts in the card\'s place (face quality) and gets Lucia\'s look');
    const nLooks = log.looks.length; h.click('[data-action="ostTab"][data-tab="looks"]'); await flush();
    check(log.looks.length === nLooks && log.creates === 1,'3D body: a page redraw is not a new look (no second load)');
    const g = D.looks.find(l=>l.kind === 'game'); log.missing = g.kits[0][0];
    h.click(`[data-action="ostLook"][data-id="${g.id}"]`); await flush(); await flush(); h.click('[data-action="ostTab"][data-tab="looks"]'); await flush();
    check(JSON.stringify(log.looks.at(-1)) === JSON.stringify(['lucia', g.kits.map(k=>D.models.flatMap(m=>m.v).find(v=>v.id === k[0])?.item3d || k[0])]),'3D body: a full outfit is sent to the stage whole');
    check(deep(Q('#ost-3d-miss')).includes(D.others[g.kits[0][0]].name),'3D body: a piece without a 3D model is named in plain words under the stage');
    h.click('[data-action="ostDel"]'); await flush();
    check(log.looks.at(-1)[1].length === g.kits.length - 1,'3D body: taking a piece off updates the stage');
    h.click('[data-action="ostWho"][data-who="1"]'); await flush(); await flush(); await flush();
    check(log.looks.at(-1)[0] === 'jason' && log.creates === 1,'3D body: switching to Jason loads him on the same stage');
    h.click('[data-action="ostWho"][data-who="0"]'); await flush();
    // the small switch: off again, kept; the card comes back, nothing more is asked
    h.click('[data-action="ost3d"][data-go="0"]'); await flush();
    const before = log.looks.length; h.click('[data-action="ostTab"][data-tab="looks"]'); await flush();
    check(h.storage.get(KEY) === '0' && log.disposed === 1 && Q('.ost-3d-card') && !Q('#ost-stage-host') && log.looks.length === before,'3D body: the small switch turns it off (kept); the portrait card comes back and nothing more is loaded');
    for (const l of LANGS) { h.language(l); await flush();
      check(!deep(Q('.ost')).includes('undefined') && !/\{(who|list)\}/.test(deep(Q('.ost'))),`3D body card in ${l}: no "undefined", no {placeholder}`); }
    h.language('en'); await flush(); }

  // closing the studio frees the stage and the picture viewer; opening it again works; a tab change empties the queue
  { const {h, log} = make('edit', '1'); await open(h);
    const c0 = log.cancels || 0; h.click('[data-action="ostTab"][data-tab="looks"]'); await flush();
    check((log.cancels || 0) === c0 + 1,'3D body: another tab empties the card-picture queue');
    h.click('[data-action="ostClose"]'); await flush();
    check(log.disposed === 1 && log.closes === 1 && !h.root.querySelector('.ost'),'3D body: closing the studio frees the 3D stage and the hidden picture viewer');
    await open(h);
    check(log.creates === 2 && log.mounts === 2 && h.root.querySelector('#ost-stage-host') && log.looks.length >= 2,'3D body: opening the studio again mounts a new stage with the look'); }
  // the owner build: on from the start (never chosen), the stage mounts at once and gets the look
  { const {h, log} = make('test_mode', null); await open(h);
    check(log.creates === 1 && log.mounts === 1 && log.looks.length === 1 && log.looks[0][0] === 'lucia' && log.looks[0][1].length > 0 && h.root.querySelector('#ost-stage-host') && !h.root.querySelector('.ost-3d-card'),
      '3D body, owner build: the stage mounts at once and gets the look, no button first'); }
  // a user who turned it off keeps it off, also in the owner build
  { const {h, log} = make('test_mode', '0'); await open(h);
    check(log.creates === 0 && h.root.querySelector('[data-action="ost3d"][data-go="1"]'),'3D body: a user\'s "off" is kept, even where the default is on'); }
  // a failure (offline, no WebGL...): the card with Try again, the piece board stays; Try again mounts a new stage
  { const {h, log} = make('edit', '1'); log.fail = 'offline'; await open(h); await flush(); await flush();
    const Q = s=>h.root.querySelector(s), again = Q('[data-action="ost3d"][data-go="1"]');
    check(log.creates === 1 && (Q('.ost-3d-card')?.attrs.class || '').split(' ').includes('failed') && again && deep(again).includes('Try again') && deep(Q('.ost-3d-card')).includes(copy.en.failed) && h.root.querySelectorAll('.ost-call').length === 8 && !Q('#ost-stage-host'),
      '3D body: when it fails, the portrait card says so with Try again, and the piece board is still there');
    log.fail = null; h.dispatch('click', again); await flush(); await flush();
    check(log.creates === 2 && Q('#ost-stage-host') && !Q('.ost-3d-card'),'3D body: Try again mounts a new stage'); }
  // the real picture queue of ui/stage3d.js (its drawing replaced): polite to savegarage.dev
  { const store = new Map([[KEY, '1']]), el = ()=>({dataset:{}, style:{}, setAttribute(){}, append(){}});
    const sb = {console, URL, Promise, setTimeout, clearTimeout, Error, JSON, Map, Set, Math, Object, Array, String, Number, Date,
      localStorage:{getItem:k=>store.get(k) ?? null, setItem:(k, v)=>store.set(k, v), removeItem:k=>store.delete(k)}, location:{href:'http://127.0.0.1/ui/index.html'},
      document:{currentScript:{src:'http://127.0.0.1/ui/stage3d.js'}, querySelectorAll:()=>[], createElement:el, head:{append(){}}, documentElement:{lang:'en'}, addEventListener(){}, getElementById:()=>null},
      CustomEvent:class { constructor(t, o) { this.type = t; this.detail = o?.detail; } }, dispatchEvent(){}, addEventListener(){}};
    sb.window = sb; vm.createContext(sb);
    new vm.Script(fs.readFileSync(path.join(here,'stage3d.js'),'utf8'),{filename:'stage3d.js'}).runInContext(sb);
    const T = sb.Stage3D, H = T._thumbHooks, drawn = [], slept = [], starts = []; let clock = 0, release = null;
    H.now = ()=>clock; H.sleep = async ms=>{ slept.push(ms); clock += ms; };
    H.draw = (who, id)=>{ drawn.push(id); starts.push(clock); clock += 50; return id === '00000001' ? new Promise(r=>{ release = ()=>r('blob:' + id); }) : Promise.resolve('blob:' + id); };
    const out = {};
    const ask = (id, alive)=>{ const p = T.thumb('lucia', id, 192, {alive}); p.then(u=>{ out[id] = u; }, e=>{ out[id] = e.code; }); return p; };
    ask('00000001'); await flush();                                            // the first one draws (and waits)
    for (let i = 2; i <= 21; i++) ask(i.toString(16).padStart(8, '0'));
    await flush();
    check(T._thumbWaiting() === 8 && Object.values(out).filter(x=>x === 'dropped').length === 12,'3D card pictures: no more than 8 wait; the oldest waiting are dropped');
    let gone = true; ask('000000aa', ()=>gone ? false : true);
    await flush();
    check(T._thumbWaiting() === 8 && out['0000000d'] === 'dropped','3D card pictures: a new ask pushes out the oldest waiting');
    release(); for (let i = 0; i < 30; i++) await flush();
    check(out['000000aa'] === 'gone' && !drawn.includes('000000aa'),'3D card pictures: a picture whose card left the page is skipped before its download');
    check(drawn.length === 8 && starts.slice(1).every((t, i)=>t - starts[i] >= 1000),'3D card pictures: at most one model download a second (starts ' + starts.join(',') + ')');
    const n = drawn.length; await ask('00000015'); await flush();
    check(drawn.length === n,'3D card pictures: a picture made once is kept, never asked again');
    for (let i = 0x30; i < 0x34; i++) ask(i.toString(16).padStart(8, '0'));
    T.thumbCancel(); for (let i = 0; i < 10; i++) await flush();
    check(T._thumbWaiting() === 0 && ['00000031','00000032','00000033'].every(id=>out[id] === 'dropped'),'3D card pictures: closing empties the queue'); }
  // 2026-12-11 review: the real ui/stage3d.js with a stand-in viewer, three.js and server (the file is unchanged; only its
  // two module imports are pointed at the test's stand-ins). net counts the /api/stage3d requests open at once.
  const real3d = () => {
    const store = new Map([[KEY, '1']]), made = [], gates = new Map(), net = {open:0, most:0, calls:[], never:new Set(), hold:new Map()};
    const any = () => new Proxy(function () {}, {get:(t, k)=>k === 'then' || typeof k === 'symbol' ? undefined : k in t ? t[k] : (t[k] = any()), apply:()=>any(), construct:()=>any()});
    const el = () => { const kids = new Map(), e = {style:{}, dataset:{}, children:[], events:[], textContent:'', className:'', classList:{add(){}, remove(){}, toggle(){}, contains:()=>false},
      setAttribute(){}, getAttribute:()=>null, addEventListener(){}, removeEventListener(){}, append(...a) { e.children.push(...a); }, remove() { e.removed = true; },
      querySelector:s=>{ if (!kids.has(s)) kids.set(s, el()); return kids.get(s); }, querySelectorAll:()=>[], dispatchEvent(ev) { e.events.push(ev); return true; }, getContext:()=>any(), clientWidth:400, clientHeight:600};
      return e; };
    class Viewer {
      constructor(host) { made.push(this); this.host = host; this.slots = new Map(); this.base = null; this.ground = null; this.log = []; this.cleared = 0; this.disposed = false;
        this.renderer = {setPixelRatio(){}, setSize(){}, domElement:{toBlob:cb=>net.blobs ? net.blobs.push(cb) : cb({size:1})}};   // net.blobs: the picture is held
        return new Proxy(this, {get:(t, k)=>k in t || k === 'then' || typeof k === 'symbol' ? t[k] : (t[k] = any())}); }
      async parse(buf) { const o = any(); o.file = buf.file; return o; }
      async loadBase(src) { this.log.push('start ' + src.file); await (gates.get(src.file) || Promise.resolve()); this.slots.clear(); const root = any(); root.file = src.file; this.base = {root, bones:new Map()}; this.log.push('done ' + src.file); return root; }
      putSlot(k, obj) { this.slots.set(k, {root:obj}); }
      removeSlot(k) { this.slots.delete(k); }
      async show(src) { const o = any(); o.file = src.file; return o; }
      clear() { this.cleared++; }
      dispose() { this.disposed = true; }
    }
    const hex = n=>n.toString(16).padStart(8, '0');
    const index = who=>({format:'astra-stage3d/1', who, base:{web:{file:'body_' + who + '.glb'}}, hair:null, layers:{},
      items:Object.fromEntries(Array.from({length:16}, (_, i)=>[hex(i + 1), {src:{web:{file:who + '_' + hex(i + 1) + '.glb'}}, slot:'top', layer:'', hides:[], hair:false, similar:i === 2}]))});
    const fetch = (url, o = {})=>{
      const path = String(url).replace(/^.*\/api\/stage3d\//, ''), file = path.startsWith('file/') ? path.slice(5) : '';
      net.calls.push(path); net.open++; net.most = Math.max(net.most, net.open);
      let done = false; const end = ()=>{ if (!done) { done = true; net.open--; } };
      return new Promise((resolve, reject)=>{
        const abort = ()=>{ end(); reject(Object.assign(new Error('aborted'), {name:'AbortError'})); };
        if (o.signal?.aborted) return abort();
        o.signal?.addEventListener('abort', abort, {once:true});
        const answer = ()=>{ if (done) return; resolve({ok:true, status:200,
          json:async ()=>{ end(); return index(path.slice(6)); },
          arrayBuffer:async ()=>{ end(); return Object.assign(new ArrayBuffer(8), {file}); }}); };
        if (net.never.has(file)) return;                                   // never answers: only an abort ends it
        if (net.hold.has(file)) { net.hold.get(file).push(answer); return; }
        setTimeout(answer, file ? 3 : 0);
      });
    };
    let blobs = 0;
    const sb = {console, Promise, Error, TypeError, JSON, Map, Set, Math, Object, Array, String, Number, Date, ArrayBuffer, Proxy, Symbol, setTimeout, clearTimeout, setImmediate, queueMicrotask, performance, AbortController, fetch,
      URL:class extends URL { static createObjectURL() { return 'blob:test/' + (++blobs); } static revokeObjectURL() {} },
      requestAnimationFrame:f=>setTimeout(f, 16), cancelAnimationFrame:clearTimeout, ResizeObserver:class { observe() {} disconnect() {} },
      localStorage:{getItem:k=>store.get(k) ?? null, setItem:(k, v)=>store.set(k, v), removeItem:k=>store.delete(k)}, location:{href:'http://127.0.0.1/ui/index.html'},
      document:{currentScript:{src:'http://127.0.0.1/ui/stage3d.js'}, querySelectorAll:()=>[], createElement:()=>el(), head:el(), body:el(), documentElement:{lang:'en'}, addEventListener() {}, getElementById:()=>null},
      CustomEvent:class { constructor(t, o) { this.type = t; this.detail = o?.detail; } }, dispatchEvent() {}, addEventListener() {}};
    sb.window = sb; sb.__imp = spec=>Promise.resolve(spec === 'three' ? any() : {Viewer});
    vm.createContext(sb);
    const src = fs.readFileSync(path.join(here,'stage3d.js'),'utf8'), imports = (src.match(/\bimport\(/g) || []).length;
    check(imports === 2,'3D stage test: stage3d.js has its two module imports (three.js, viewer3d.js)');
    new vm.Script(src.replace(/\bimport\(/g, '__imp('),{filename:'stage3d.js'}).runInContext(sb);
    const until = async (f, n = 600)=>{ for (let i = 0; i < n && !f(); i++) await new Promise(r=>setTimeout(r, 2)); return f(); };
    return {T:sb.Stage3D, sb, store, made, gates, net, hex, el, until, mount:opts=>sb.Stage3D.mount(el(), Object.assign({pose:'rest'}, opts))};
  };
  // Lucia -> Jason -> Lucia clicked quickly, Jason's body still loading: Lucia stays (the latest call wins)
  { const R = real3d(), st = R.mount(), a = R.hex(1), b = R.hex(2);
    const r1 = await st.setLook('lucia', [{item:a}]), v = R.made[0];
    check(r1.ok && v.base.root.file === 'body_lucia.glb' && [...v.slots.keys()].join() === a,'3D stage test: Lucia is on show with her piece');
    let open; R.gates.set('body_jason.glb', new Promise(r=>{ open = r; }));
    const p2 = st.setLook('jason', [{item:b}]);
    check(await R.until(()=>v.log.includes('start body_jason.glb')),'3D stage test: Jason\'s body is loading');
    const p3 = st.setLook('lucia', [{item:a}]);
    for (let i = 0; i < 30; i++) await flush();
    open();
    const [r2, r3] = await Promise.all([p2, p3]);
    check(r2.reason === 'stale' && r3.ok && JSON.stringify(r3.shown) === JSON.stringify([a]) && v.base.root.file === 'body_lucia.glb' && [...v.slots.keys()].join() === a,
      '3D stage: Lucia -> Jason -> Lucia clicked quickly (Jason\'s body still loading) ends with Lucia\'s body and piece, not Jason\'s (body ' + v.base.root.file + ', pieces ' + [...v.slots.keys()].join() + ')');
    st.dispose(); }
  // a card picture: drawn and freed on close; closing the studio or turning 3D off while its model is on its way stops it,
  // and no new hidden viewer (a WebGL context) is made after the close
  { const R = real3d(); let res;
    R.T.thumb('lucia', R.hex(1), 192).then(u=>{ res = u; }, e=>{ res = e.code; });
    await R.until(()=>res !== undefined, 1500);
    const made = R.made.length, host = R.sb.document.body.children[0]; R.T.thumbClose();
    check(/^blob:/.test(res) && made === 1 && R.made[0].disposed && host?.removed,'3D card pictures test: a picture is drawn, and closing frees its hidden viewer (' + res + ', viewers ' + made + ')'); }
  for (const how of ['close', 'off']) {
    const R = real3d(), file = 'lucia_' + R.hex(1) + '.glb'; let res;
    R.net.hold.set(file, []);
    R.T.thumb('lucia', R.hex(1), 192).then(u=>{ res = u; }, e=>{ res = e.code; });
    check(await R.until(()=>R.net.hold.get(file).length === 1),'3D card pictures test: the picture\'s model is on its way (' + how + ')');
    if (how === 'close') R.T.thumbClose(); else R.T.setEnabled(false);
    for (const f of R.net.hold.get(file)) f();
    await R.until(()=>res !== undefined, 300);
    await new Promise(r=>setTimeout(r, 120));                                   // the idle wait and the drawing would have run by now
    check(res === 'gone' && R.made.length === 0 && R.sb.document.body.children.length === 0,
      `3D card pictures: ${how === 'close' ? 'closing the studio' : 'turning 3D off'} while a picture is on its way stops it; no hidden viewer is made after that (result ${res}, viewers ${R.made.length})`); }
  // 2026-12-11 repair: closing the studio also stops a picture whose model already came (its idle wait), one drawn but
  // not yet handed out, and one waiting its turn in the one-a-second gap
  { const R = real3d(), file = 'file/lucia_' + R.hex(1) + '.glb'; let res;
    R.T.thumb('lucia', R.hex(1), 192).then(u=>{ res = u; }, e=>{ res = e.code; });
    check(await R.until(()=>R.net.calls.includes(file) && R.net.open === 0),'3D card pictures test: the picture\'s model has come');
    R.T.thumbClose();
    await R.until(()=>res !== undefined, 300); await new Promise(r=>setTimeout(r, 120));
    check(res === 'gone' && R.made.length === 0 && R.sb.document.body.children.length === 0,
      '3D card pictures: closing the studio after the picture\'s model came stops it; no hidden viewer is made after that (result ' + res + ', viewers ' + R.made.length + ')'); }
  { const R = real3d(); let res; R.net.blobs = [];
    R.T.thumb('lucia', R.hex(1), 192).then(u=>{ res = u; }, e=>{ res = e.code; });
    check(await R.until(()=>R.net.blobs.length === 1),'3D card pictures test: the picture is being made');
    R.T.thumbClose(); R.net.blobs[0]({size:1});
    await R.until(()=>res !== undefined, 300);
    check(res === 'gone' && R.made.length === 1 && R.made[0].disposed,'3D card pictures: closing the studio while a picture is made hands out no picture (result ' + res + ')'); }
  { const R = real3d(), H = R.T._thumbHooks, a = R.hex(1), b = R.hex(2), out = {}; let wake = null;
    const ask = id=>R.T.thumb('lucia', id, 192).then(u=>{ out[id] = u; }, e=>{ out[id] = e.code; });
    H.now = ()=>0;                                                              // the second picture always waits its turn
    ask(a); await R.until(()=>out[a] !== undefined, 1500);
    H.sleep = ()=>new Promise(r=>{ wake = r; });
    ask(b); check(await R.until(()=>wake !== null),'3D card pictures test: the second picture waits its turn');
    const made = R.made.length; R.T.thumbClose(); wake();
    await R.until(()=>out[b] !== undefined, 300); await new Promise(r=>setTimeout(r, 120));
    check(/^blob:/.test(out[a]) && out[b] === 'gone' && made === 1 && R.made.length === made && R.sb.document.body.children.every(x=>x.removed),
      '3D card pictures: closing the studio while a picture waits its turn stops it; no hidden viewer is made after that (second ' + out[b] + ', viewers made after the close ' + (R.made.length - made) + ')'); }
  // the model downloads: at most 3 open at a time, the body first; a download that never answers ends as 'offline'
  // after the time limit and frees its place; a newer look is not held up by the old one's queue
  const race = (p, ms)=>Promise.race([p, new Promise(r=>setTimeout(()=>r({hung:true}), ms))]);
  { const R = real3d(), st = R.mount(), r = await race(st.setLook('jason', Array.from({length:10}, (_, i)=>({item:R.hex(i + 1)}))), 5000);
    const files = R.net.calls.filter(c=>c.startsWith('file/'));
    check(r.ok && r.shown.length === 10 && files.length === 11 && files[0] === 'file/body_jason.glb' && R.net.most <= 3 && R.net.open === 0,
      '3D stage: a look of 10 pieces never has more than 3 model downloads open at once, the body first (most open: ' + R.net.most + ', first: ' + files[0] + ')');
    st.dispose(); }
  { const R = real3d(), st = R.mount();
    if (R.T._net) R.T._net.ms = 40;
    for (let i = 1; i <= 4; i++) R.net.never.add('lucia_' + R.hex(i) + '.glb');
    const r = await race(st.setLook('lucia', Array.from({length:7}, (_, i)=>({item:R.hex(i + 1)}))), 4000);
    check(r.ok && r.missing.length === 4 && r.missing.every(m=>m.reason === 'offline') && r.shown.length === 3 && R.net.open === 0 && R.net.most <= 3,
      '3D stage: a download that never answers ends as "offline" after the time limit and frees its place for the next (' + (r.hung ? 'still waiting' : 'missing ' + r.missing.length + ', shown ' + r.shown.length + ', open ' + R.net.open) + ')');
    st.dispose(); }
  { const R = real3d(), st = R.mount(), slow = Array.from({length:10}, (_, i)=>({item:R.hex(i + 1)}));
    await st.setLook('lucia', []);
    for (const p of slow) R.net.hold.set('lucia_' + p.item + '.glb', []);
    const p1 = st.setLook('lucia', slow);
    await R.until(()=>R.net.open >= 3);
    const p2 = st.setLook('lucia', [{item:R.hex(11)}, {item:R.hex(12)}]);
    const r2 = await race(p2, 3000), r1 = await race(p1, 3000);
    const asked = R.net.calls.filter(c=>slow.some(p=>c === 'file/lucia_' + p.item + '.glb')).length;
    check(r2.ok && JSON.stringify(r2.shown) === JSON.stringify([R.hex(11), R.hex(12)]) && r1.reason === 'stale' && asked === 3 && R.net.open === 0,
      '3D stage: a newer look is not held up by the old one\'s downloads; the old one\'s waiting requests leave the queue unasked (asked ' + asked + ' of 10, newer ' + (r2.hung ? 'still waiting' : 'ok') + ')');
    st.dispose(); }
  // isSimilar(who, item): the card's 'similar model' mark from the loaded index, at once, never a request
  { const R = real3d(), st = R.mount(), n0 = R.net.calls.length;
    check(typeof R.T.isSimilar === 'function' && R.T.isSimilar('lucia', R.hex(3)) === undefined && R.net.calls.length === n0,'3D stage: isSimilar is undefined before the index is loaded, and asks nothing');
    const r = await st.setLook('lucia', [{item:R.hex(1)}, {item:R.hex(3)}]), n1 = R.net.calls.length;
    check(r.ok && JSON.stringify(r.similar) === JSON.stringify([R.hex(3)]),'3D stage: the look\'s result still names the stand-in piece in similar');
    check(typeof R.T.isSimilar === 'function' && R.T.isSimilar('lucia', R.hex(3)) === true && R.T.isSimilar('lucia', 3) === true && R.T.isSimilar('lucia', R.hex(5)) === false && R.T.isSimilar('lucia', R.hex(0x20)) === undefined
      && R.T.isSimilar('jason', R.hex(3)) === undefined && R.T.isSimilar('lucia', 'x') === undefined && R.net.calls.length === n1,
      '3D stage: isSimilar is true for a stand-in model, false for an exact one, undefined for a piece without a model or an index not loaded; no request');
    st.dispose(); }
  console.log('PASS: Outfit studio real 3D body (stand-in Stage3D): users\' first time (no request, button), the click (mounted, look, kept), redraws, full outfit, missing pieces named, Jason, off again, owner build at once, off kept, failure with Try again, 10 languages.');
}
// 2026-12-10 Trophies by name (Trial; engine trophies.py): the list in Trophies & Map above the record sets: 11 to set one by
// one after a question, 44 only the game gives with a reason, story ones hidden until Show spoilers, the filter, never part
// of Max everything or the record button, the Review line, /api/patch's 'trophies', the texts in ten languages, the credits
async function trophyChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const h = createHarness(), EN = h.sandbox.UI_COPY.en;
  h.scenario('edit');
  const box = () => h.doc.getElementById('trophy-list'), rows = () => box().querySelectorAll('.tr-row'), row = id => h.root.querySelector(`[data-trophy="${id}"]`);
  const set = id => `[data-action="trSet"][data-id="${id}"]`, review = () => deep(h.doc.getElementById('review-list'));
  h.click('[data-action="edCat"][data-cat="trophies"]'); await flush(); await flush();
  const D = h.sandbox.SaveDemo.trophies();
  check(D.trophies.length === 55 && D.trophies.filter(x=>x.settable).length === 11 && D.summary.settable === 11,'Trophies: 55 in the list, 11 can be set');
  check(box() && rows().length === 11 && deep(box()).includes('Trophies by name') && deep(box()).includes(EN.trRisk) && deep(box()).includes('trophies you can set are done'),'Trophies: title, the two counts, the warning, the 11 rows');
  check(box().querySelector('h3')?.querySelector('.trial-chip') && deep(box().querySelector('h3')).includes('Trophies by name'), 'Trophies by name: the title says Trial (2026-12-11)');
  check(h.root.innerHTML.indexOf('id="trophy-list"') < h.root.innerHTML.indexOf('trophy-card') && deep(h.root.querySelector('.trophy-card')).includes('Record sets'),'Trophies: the record sets stay below, with their own title');
  check(D.trophies.filter(x=>x.settable).every(x=>row(x.id).querySelector('.trial-chip') && deep(row(x.id)).includes(x.name) && deep(row(x.id)).includes(x.todo) && row(x.id).querySelector('.tr-' + x.grade) && !!h.root.querySelector(set(x.id)) === (x.state !== 'done' && !x.given)),'Trophies: each of the 11 has its name, what to do, its grade, Trial, and Set to done unless it is done or marked as given');
  check(deep(row('dime_on_the_dollar')).includes('$87,500') && deep(row('dime_on_the_dollar')).includes('$250,000') && deep(row('whip_it_good')).includes('64'),'Trophies: progress with numbers, dollars as dollars');
  check(!h.doc.getElementById('tr-game') && !row('trust'),'Trophies: the ones the game must give are folded');
  // 2026-12-11: Earn Cash on a save without every race area says not proven, with the one-race note; Top Fun keeps SG's word
  check(deep(row('earn_cash_not_kudos')).includes(EN.trProof_open + ' ' + EN.trNote_onerace) && !deep(row('earn_cash_not_kudos')).includes(EN.trProof_sg) && deep(row('top_fun')).includes(EN.trProof_sg),'Earn Cash, Not Kudos: not proven here, the game may give it after one race won; Top Fun keeps Save Garage\'s report');
  // a trophy the save marks as given, part-way: no button, the same words as the done ones, counted as done
  { const olt = row('one_last_thing'), x = D.trophies.find(y=>y.id === 'one_last_thing');
    check(x.given && x.state === 'partial' && !h.root.querySelector(set('one_last_thing')) && deep(olt).includes(EN.trGiven) && olt.attrs.class.includes(' done') && !deep(olt).includes(EN.trSets_one_last_thing) && deep(olt).includes('33'),'A trophy the save marks as given: no button, "Marked as yours in this save", also part-way'); }
  check(!deep(h.root.querySelector('[data-action="toggleFeature"][data-feature="map"]')).includes('The Goodtime State'),'The map card: no word about The Goodtime State while it is not ready');
  // the question: refused, nothing is set; yes, it is in the Review; Undo asks nothing
  let asked = [];
  h.sandbox.confirm = m=>{ asked.push(m); return false; };
  h.click(set('earn_cash_not_kudos'));
  check(asked.length === 1 && asked[0].startsWith('Earn Cash, Not Kudos (Trial): sets its progress to done.') && asked[0].includes('A trophy cannot be taken back.') && !row('earn_cash_not_kudos').attrs.class.includes(' on') && !review().includes('Trophy progress'),'Trophies: Set to done asks first; refused, nothing is set');
  h.sandbox.confirm = m=>{ asked.push(m); return true; };
  h.click(set('earn_cash_not_kudos'));
  check(asked.length === 2 && row('earn_cash_not_kudos').attrs.class.includes(' on') && review().includes('Trophy progress: Earn Cash, Not Kudos') && !('disabled' in h.root.querySelector('[data-action="patch"]').attrs),'Trophies: yes sets it, the Review lists it and Prepare changes opens');
  check(/Trial picks: 1\./.test(deep(h.doc.getElementById('review-list').querySelector('.basket-trial'))), 'Trophies: the Review\'s Trial note counts the picked trophy (2026-12-11)');
  h.click(set('earn_cash_not_kudos'));
  check(asked.length === 2 && !row('earn_cash_not_kudos').attrs.class.includes(' on') && !review().includes('Trophy progress'),'Trophies: Undo asks nothing and takes it out');
  check(!h.doc.getElementById('review-list').querySelector('.basket-trial'), 'Trophies: after Undo the Trial note is gone');
  // The Goodtime State: one area is left for the player; not together with the map card; a map that is open has no button
  h.click(set('the_goodtime_state'));
  check(asked.length === 3 && asked[2].includes('leaves one area covered') && asked[2].includes('Other trophies may come too.') && asked[0].includes('Other trophies may come too.') && asked[2].includes('Keep a backup'),'The Goodtime State: its own question');
  check(deep(row('the_goodtime_state')).includes('Saint Attaway Islands') && deep(row('the_goodtime_state')).includes('151 in all') && deep(row('the_goodtime_state')).includes('738'),'The Goodtime State: says what stays covered');
  { const g = deep(row('the_goodtime_state')); check(g.includes('an island group') && g.split('boat or aircraft').length === 2 && g.includes('only later in the story') && g.includes('The other map regions are marked as visited'),'The Goodtime State: an island group (boat or aircraft), maybe only later in the story, the other regions visited, said once'); }
  h.click(set('the_goodtime_state'));
  h.click('[data-action="toggleFeature"][data-feature="map"]'); h.click(set('the_goodtime_state'));
  check(asked.length === 3 && !row('the_goodtime_state').attrs.class.includes(' on'),'The Goodtime State: not together with Full map revealed');
  h.click('[data-action="toggleFeature"][data-feature="map"]');
  // the other order: picked first, then the map card or Max everything: the trophy is taken out, and the page says why
  const toastText = () => deep(h.doc.getElementById('toasts'));
  h.click(set('the_goodtime_state')); const picked = row('the_goodtime_state').attrs.class.includes(' on');
  h.click('[data-action="toggleFeature"][data-feature="map"]');
  check(asked.length === 4 && picked && !row('the_goodtime_state').attrs.class.includes(' on') && toastText().includes(EN.trMapUnpick) && !review().includes('Trophy progress'),'The Goodtime State, then Full map revealed: the trophy is taken out, a toast says why');
  h.click('[data-action="toggleFeature"][data-feature="map"]');
  h.click(set('the_goodtime_state')); const picked2 = row('the_goodtime_state').attrs.class.includes(' on');
  // never in bulk
  h.click('[data-action="maxEverything"]'); await flush(); h.click('[data-action="recordsAll"]');
  check(asked.length === 5 && picked2 && !review().includes('Trophy progress') && rows().every(r=>!r.attrs.class.includes(' on')) && toastText().includes(EN.trMapUnpick),'Trophies: Max everything and the record button set none of them, and take out The Goodtime State picked before');
  // the fold, the spoilers, the filter
  h.click('[data-action="trFold"]');
  const hiddenOnes = D.trophies.filter(x=>x.hidden);
  check(rows().length === 55 && h.doc.getElementById('tr-game').querySelectorAll('.tr-row').length === 44 && !h.doc.getElementById('tr-game').querySelectorAll('[data-action="trSet"]').length,'Trophies: the fold opens the 44 others, none with a button');
  check(hiddenOnes.length > 20 && hiddenOnes.every(x=>!h.root.innerHTML.includes(x.todo.replace(/&/g,'&amp;').replace(/'/g,'&#39;')) && deep(row(x.id)).includes('Hidden trophy')),'Trophies: the story ones show no name and no text before Show spoilers');
  check(D.trophies.filter(x=>!x.settable && !x.given).every(x=>deep(row(x.id)).includes(EN['trWhy_' + x.reason])),'Trophies: each of the others says why the editor cannot set it');
  h.click('[data-action="trSpoil"]');
  check(hiddenOnes.every(x=>deep(row(x.id)).includes(x.name) && deep(row(x.id)).includes(x.todo)) && !deep(box()).includes('Hidden trophy'),'Trophies: Show spoilers shows them');
  h.click('[data-action="trFilter"][data-f="done"]');
  check(rows().length === D.summary.done && row('trust') && !row('cunning_stunts'),'Trophies: filter Done');
  h.click('[data-action="trFilter"][data-f="todo"]');
  check(rows().length === 55 - D.summary.done && !row('trust') && row('cunning_stunts'),'Trophies: filter To do');
  // the texts: every one in every language, and translated
  const keys = Object.keys(EN).filter(k=>/^tr[A-Z]/.test(k) && k !== 'trialTag'), same = new Set(['trG_gold','trG_platinum','trTitle','trF_done','trDone']);
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) { const T = h.sandbox.UI_COPY[lang];
    check(D.trophies.every(x=>x.settable ? T['trSets_' + x.id] && T['trProof_' + x.proof] : T['trWhy_' + x.reason]) && keys.every(k=>typeof T[k] === 'string' && T[k].trim() && (lang === 'en' || same.has(k) || !/^tr(Why|Sets|Proof|Ask|Risk|Intro|Game|Mine|Spoil|Set)/.test(k) || T[k] !== EN[k])),`${lang}: the trophy texts are there and translated`);
    check(['{place}','{n}'].every(m=>T.trCovered.includes(m) && T.trCoveredLand.includes(m)) && T.trMapReady.includes('{place}') && T.trNote_onerace && T.trMapUnpick,`${lang}: The Goodtime State and Earn Cash words, with their {marks}`);
    check(T.trAsk.includes('{name}') && T.trReview.includes('{name}') && ['layout','map_open','verify_failed','failed','unknown_trophy','not_settable'].every(k=>T.errors['trophy_' + k] && (lang === 'en' || T.errors['trophy_' + k] !== EN.errors['trophy_' + k])),`${lang}: the trophy question and error texts`); }
  h.scenario('about');
  { const a = deep(h.root.querySelector('.main-card')); check(a.includes('Trophies (Trial)') && a.includes('come from Save Garage by NotHGM, GPL-3.0'),'About & credits names Save Garage for the trophies'); }
  // real transport (memory only): the list is asked for once when the category opens, Prepare sends the chosen ids
  const real = createHarness(false); await flush();
  const posts = [], server = real.sandbox.SaveDemo.create('edit').state;
  real.sandbox.confirm = ()=>true;
  real.sandbox.fetch = async(url,options = {})=>{
    if (options.method === 'POST') { posts.push({url,body:JSON.parse(options.body || '{}')}); return {ok:true,json:async()=>url === '/api/trophies' ? JSON.parse(JSON.stringify(D)) : url === '/api/patch' ? {job:server.job?.id || 'j-x'} : {}}; }
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
  };
  await real.timeouts.pop().fn();
  check(!posts.some(p=>p.url === '/api/trophies'),'Trophies: nothing is asked for before the category is open');
  real.click('[data-action="edCat"][data-cat="trophies"]'); await flush(); await flush();
  const reads = posts.filter(p=>p.url === '/api/trophies');
  check(reads.length === 1 && Object.keys(reads[0].body).join() === 'slot','Trophies: /api/trophies {slot} once');
  real.click('[data-action="trSet"][data-id="stick_fiddler"]'); real.click('[data-action="trSet"][data-id="top_fun"]');
  real.click('[data-action="patch"]'); await flush();
  { const patch = posts.find(p=>p.url === '/api/patch'); check(patch && JSON.stringify(patch.body.trophies) === '["stick_fiddler","top_fun"]' && patch.body.changes.length === 0 && patch.body.slot === reads[0].body.slot,'Trophies: Prepare sends the chosen ids and nothing else'); }
  { // an answer that comes after the list was read anew is thrown away; an open map and a map that is ready have no button
    const late = createHarness(false); await flush();
    const srv = late.sandbox.SaveDemo.create('edit').state, waits = [];
    late.sandbox.fetch = async(url,options = {})=>url === '/api/trophies' ? new Promise(ok=>waits.push(d=>ok({ok:true,json:async()=>d}))) : {ok:true,json:async()=>options.method === 'POST' ? {} : JSON.parse(JSON.stringify(srv))};
    await late.timeouts.pop().fn();
    const as = patch => { const d = JSON.parse(JSON.stringify(D)); Object.assign(d.trophies.find(x=>x.id === 'the_goodtime_state'), patch); return d; };
    const gt = () => late.root.querySelector('[data-trophy="the_goodtime_state"]');
    late.click('[data-action="edCat"][data-cat="trophies"]'); await flush();
    late.click('[data-action="toggleFeature"][data-feature="uniquecars"]'); late.click('[data-action="resetAll"]'); await flush();
    check(waits.length === 2,'Trophies: undo all reads the list again');
    waits[1](as({state:'partial',value:888,place:null,leaves:0,blocked:'mapopen'})); await flush(); await flush();
    check(gt() && deep(gt()).includes('The map is open already') && !gt().querySelector('[data-action="trSet"]') && !gt().querySelector('.tr-done'),'The Goodtime State: map open: says so, no button');
    waits[0](as({})); await flush(); await flush();
    check(deep(gt()).includes('The map is open already'),'Trophies: the late answer of the older read is thrown away');
    late.click('[data-action="toggleFeature"][data-feature="uniquecars"]'); late.click('[data-action="resetAll"]'); await flush();
    waits[2](as({state:'ready',value:738})); await flush(); await flush();
    check(deep(gt()).includes('Your turn') && deep(gt()).includes('Saint Attaway Islands') && !gt().querySelector('[data-action="trSet"]'),'The Goodtime State: ready: the player\'s turn');
    check(deep(late.root.querySelector('[data-action="toggleFeature"][data-feature="map"]')).includes('Also opens Saint Attaway Islands, the area left for The Goodtime State.'),'The Goodtime State ready: the map card says it opens the area left for the trophy');
    late.click('[data-action="toggleFeature"][data-feature="uniquecars"]'); late.click('[data-action="resetAll"]'); await flush();
    waits[3](as({state:'ready',value:700,place:'Millport',leaves:120,island:false})); await flush(); await flush();
    check(deep(gt()).includes('Stays covered: Millport and parts near it (120 in all).') && !deep(gt()).includes('boat'),'The Goodtime State: a region on land has its own words, no boat');
  }
  { // a map typed into its row, then Prepare at once (no redraw between): The Goodtime State stays out of the Prepare
    const typed = createHarness(false); await flush();
    const sent = [], srv = typed.sandbox.SaveDemo.create('edit').state;
    typed.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { sent.push({url,body:JSON.parse(options.body || '{}')}); return {ok:true,json:async()=>url === '/api/trophies' ? JSON.parse(JSON.stringify(D)) : url === '/api/patch' ? {job:'j-x'} : {}}; } return {ok:true,json:async()=>JSON.parse(JSON.stringify(srv))}; };
    await typed.timeouts.pop().fn();
    typed.click('[data-action="edCat"][data-cat="trophies"]'); await flush(); await flush();
    typed.click('[data-action="trSet"][data-id="the_goodtime_state"]');
    const on = typed.root.querySelector('[data-trophy="the_goodtime_state"]').attrs.class.includes(' on'), box = typed.root.querySelector('[data-money="fog:0:0"]');
    box.value = '888'; typed.dispatch('focusout', box); typed.click('[data-action="patch"]'); await flush();   // typed, then the button: no redraw between
    const p = sent.find(x=>x.url === '/api/patch');
    check(on && p && !('trophies' in p.body) && p.body.changes.some(c=>c.src === 'fog' && c.newValue === 888) && deep(typed.doc.getElementById('toasts')).includes(EN.trMapUnpick),'The Goodtime State, then the map typed in its row and Prepare at once: the trophy stays out, a toast says why');
  }
  { // 2026-12-11 the joined update: the History names the Completion picks, the Outfit editor, the pocket items and the trophies (they read "Other item")
    const real = createHarness(false); await flush();
    const srv = real.sandbox.SaveDemo.create('edit').state, posts = [];
    const hist = {items:[{t:1795900000,console:'PS5',account:'A',owner:'a',restored:false,slots:[{file:'sdimg_SAVEDATASARC0001',subtitle:'S',changes:[{kind:'completion',from:0,to:3},{kind:'bank',from:1,to:2},{kind:'outfit_editor',from:0,to:1},{kind:'pocket',from:0,to:2},{kind:'trophies',from:0,to:1}]}]}]};
    real.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { posts.push(url); return {ok:true,json:async()=>JSON.parse(JSON.stringify(url === '/api/history' ? hist : {}))}; } return {ok:true,json:async()=>JSON.parse(JSON.stringify(srv))}; };
    await real.timeouts.pop().fn();
    real.click('#nav-history'); await flush(); await flush();
    const rows = real.root.querySelectorAll('.hist-changes li').map(li=>deep(li).replace(/\s+/g,' ').trim());
    check(posts.includes('/api/history') && rows.length === 5 && rows[0].startsWith('Completion') && rows[2].startsWith('Outfit editor') && rows[3].startsWith('Pocket items') && rows[4].startsWith('Trophies by name') && !rows.some(r=>r.startsWith(EN.other)),
      'History: the Completion picks, the Outfit editor, the pocket items and the trophies have their own names, in the order they were applied', rows.join(' | '));
  }
  console.log('PASS: 2026-12-10 Trophies by name (Trial): 11 to set one by one with the question, 44 with a reason, spoilers, filter, never in bulk, Review, /api/trophies and /api/patch, 10 languages, About & credits.');
}
// 2026-12-10 Play as an NPC (Trial; engine play_as): the card "Play as Mandy" in its own titled group in Character & Skills,
// the question before it turns on, Max everything leaves it off, the Review line, the 0 -> 1 change Prepare sends, a save
// that has the look already, the error texts in every language, the credits
async function playAsChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const h = createHarness(), EN = h.sandbox.UI_COPY.en;
  h.scenario('edit');
  const pane = () => h.doc.getElementById('ecat-pane-character'), grp = () => h.doc.getElementById('xpack-character');
  const feat = id => h.root.querySelector(`[data-feature="${id}"]`), pressed = id => feat(id)?.attrs['aria-pressed'] === 'true';
  const reviewText = () => deep(h.doc.getElementById('review-list'));
  check(grp() && pane().querySelector('#xpack-character') && deep(grp()).includes('Play as an NPC · Trial') && deep(grp()).includes('Lucia takes the look of another character. New: keep a backup of your save.') && !/not tested on a PS5/.test(deep(grp())),'Play as an NPC: its own titled group in Character & Skills, with its line');
  check(grp().querySelector('[data-feature="playas"]') && grp().querySelector('[data-feature="playas"]').querySelector('.trial-chip') && deep(feat('playas')).includes('Play as Mandy'),'Play as Mandy: the card is in the group, with a Trial chip');
  check(['skills','health','focus','profile'].every(id=>!grp().querySelector(`[data-feature="${id}"]`)) && !pane().querySelector('.ecat-feats').querySelector('[data-feature="playas"]') && pane().querySelectorAll('.xpack').length === 1 && !h.doc.getElementById('xpack-trophies').querySelector('[data-feature="playas"]'),'Play as Mandy: not mixed in with the other Character cards, and not in the Exploration pack');
  check(deep(feat('playas')).includes('Lucia → Mandy: body, face, hair and clothes. To be Lucia again, load a save from before.') && !('disabled' in feat('playas').attrs),'Play as Mandy: the card says what changes and that there is no way back here');
  // 2026-12-11 (the owner: "add it to out tool with her image"): her picture on the card, in place of the icon
  { const c = feat('playas'), box = c && c.querySelector('.feature-pic'), im = box && box.querySelector('image'), names = el => String(el.attrs.class || '').split(/\s+/);
    const others = h.root.querySelectorAll('.ecat-feat').filter(x=>x.attrs['data-feature'] !== 'playas');
    check(box && box.attrs['aria-hidden'] === 'true' && im && im.attrs.href === 'playas-mandy.webp' && names(c).includes('pic-feat') && c.querySelectorAll('image').length === 1 && c.querySelectorAll('.ico').length === 1 && box.querySelectorAll('.ico').length === 1,'Play as Mandy: the card shows her picture (playas-mandy.webp, decoration) in place of the icon; the icon sits under it, in the picture box, for a build without the file');
    check(others.length >= 4 && others.every(x=>!x.querySelector('.feature-pic') && !x.querySelector('image') && !names(x).includes('pic-feat')),'Play as Mandy: no other card has a picture', others.length);
    // the lead, 2026-12-11: the picture stays out of every build but the owner's while the card is owner only. The build
    // takes it out with the Play as modules (tools/build_editor.ps1 $ownerOnlyUi) and runs this test in every snapshot, so:
    // the file is in ui exactly where both modules are in engine, and where it is, it is a small WebP
    const mods = ['play_as.py','play_as_looks.py'].map(f=>fs.existsSync(path.join(here,'../engine',f)));
    const pf = path.join(here,'playas-mandy.webp'), pb = fs.existsSync(pf) ? fs.readFileSync(pf) : null;
    check(mods[0] === mods[1] && !!pb === mods[0],'Play as Mandy: the picture file is in ui exactly where the Play as modules are in engine (the source and the owner’s build; no other build)');
    check(!pb || (pb.length > 2000 && pb.length < 65536 && pb.slice(0,4).toString('latin1') === 'RIFF' && pb.slice(8,12).toString('latin1') === 'WEBP'),'Play as Mandy: where the picture file ships, it is a WebP under 64 KB');
    const css = fs.readFileSync(path.join(here,'styles.css'),'utf8');
    check(/\.feature\.pic-feat\{grid-template-columns:22px 56px minmax\(0,1fr\)/.test(css) && /\.feature-pic\{[^}]*width:56px;height:56px[^}]*overflow:hidden/.test(css) && /\.feature-pic \.fa-pimg\{position:absolute;inset:0;[^}]*width:100%;height:100%/.test(css) && /\.feature-pic\{position:relative;display:grid;place-items:center;/.test(css) && /\.feature-pic>\.ico\{width:26px;height:26px\}/.test(css),'Play as Mandy: the picture has its place and its size on the card and covers the icon under it (styles)');
    // the picture is unseen until its file has loaded once: a build without the file (every build but the owner's) shows the
    // icon and never the browser's broken-picture sign. The page learns of the load from the image's own load event
    check(!names(box).includes('pic-ok') && /\.feature-pic \.fa-pimg\{[^}]*;opacity:0\}/.test(css) && /\.feature-pic\.pic-ok \.fa-pimg\{opacity:1\}/.test(css) && /\.feature-pic\.pic-ok>\.ico\{visibility:hidden\}/.test(css),'Play as Mandy: before its file has loaded the picture is unseen and the icon shows');
    check((h.root.listeners.load || []).length === 1,'Play as Mandy: the page listens for the picture’s load');
    h.dispatch('load', c);
    h.dispatch('load', im); }
  // a demo scene whose first save's Play as row says v (1: Lucia has the look); pol: what the policy says besides
  const withLook = async (scene, v, pol = {}, prep = null) => { const q = createHarness(), D = q.sandbox.SaveDemo;
    q.sandbox.SaveDemo = {...D, create:id=>{ const f = {...D.create(id)}; f.state = JSON.parse(JSON.stringify(f.state)); Object.assign(f.state.policy, pol);
      for (const i of f.state.slots[0].items) if (i.kind === 'playas') i.value = v; return f; }};
    if (prep) prep(q);
    q.scenario(scene); for (let k = 0; k < 6; k++) await flush(); return q; };
  // the question: refused, the card stays off; yes, it turns on
  let asked = [];
  h.sandbox.confirm = m=>{ asked.push(m); return false; };
  h.click('[data-action="toggleFeature"][data-feature="playas"]');
  check(asked.length === 1 && asked[0].startsWith('Play as Mandy (Trial): Lucia gets Mandy’s body, face, hair and clothes in this save. Saved outfits this editor added to the save for Lucia can be replaced.') && asked[0].includes('This editor cannot turn it back: to be Lucia again, load a save from before. Changing clothes in the game with this look is not tested yet. Keep a backup of your save.') && !/not tested on a PS5/.test(asked[0]) && asked[0].includes('Keep a backup of your save') && !pressed('playas') && !reviewText().includes('Play as Mandy'),'Play as Mandy: asks first; refused, it stays off');
  h.sandbox.confirm = m=>{ asked.push(m); return true; };
  h.click('[data-action="toggleFeature"][data-feature="playas"]');
  check(asked.length === 2 && pressed('playas') && reviewText().includes('Play as Mandy') && reviewText().includes('· Lucia · trial') && reviewText().includes('new look'),'Play as Mandy: yes turns it on and the Review lists it with its trial tag');
  check(String(feat('playas').querySelector('.feature-pic').attrs.class || '').split(/\s+/).includes('pic-ok') && feat('playas').querySelectorAll('.pic-ok').length === 1 && h.root.querySelectorAll('.pic-ok').length === 1,'Play as Mandy: once its file has loaded the card shows the picture, and a redraw keeps it');
  h.click('[data-action="toggleFeature"][data-feature="playas"]');
  check(asked.length === 2 && !pressed('playas') && !reviewText().includes('Play as Mandy'),'Play as Mandy: turning it off asks nothing and takes it out of the Review');
  // Max everything: it stays off
  h.click('[data-action="maxEverything"]'); await flush();
  check(pressed('money') && feat('playas') && !pressed('playas') && !reviewText().includes('Play as Mandy'),'Max everything: Play as Mandy stays off');
  // a save that has the look already: the card says so and cannot be pressed
  h.scenario('edit');
  h.click('[data-action="ddToggle"][data-dd="save"]');
  h.click('[data-action="pickSlot"][data-value="sdimg_SAVEDATASARC0002"]');
  check(feat('playas') && 'disabled' in feat('playas').attrs && deep(feat('playas')).includes('Lucia already has Mandy’s look in this save. Saved outfits and “Wear it now” are off for Lucia here.'),'A save with the look on: the card says Lucia already has it and what is off for her, disabled');
  h.click('[data-action="maxEverything"]'); await flush();
  check(/→/.test(reviewText()) && !pressed('playas') && !reviewText().includes('Play as Mandy'),'A save with the look on: Max everything fills the Review, without Play as Mandy');
  // saved outfits and a "Play as" look never go together (the engine refuses both ways): the page does not offer it
  { const rl = q=>deep(q.doc.getElementById('review-list')), OUT = 'Saved outfits for Lucia', card = '[data-action="toggleFeature"][data-feature="playas"]';
    const note = q=>q.doc.getElementById('playas-off'), settle = async ()=>{ for (let k = 0; k < 14; k++) await flush(); };
    for (const v of [0, 1]) { const q = await withLook('edit', v); q.click('[data-action="maxEverything"]'); await settle();
      check(rl(q).includes('999,999,999') && rl(q).includes('New clothes for Lucia') && rl(q).includes(OUT) === !v,v ? 'The look on: Max everything adds no saved outfits for Lucia, but her clothes and the money' : 'Control, the look off: Max everything adds saved outfits for Lucia'); }
    { const q = await withLook('edit', 0); q.sandbox.confirm = ()=>true; q.click(card); q.click('[data-action="maxEverything"]'); await settle();
      check(rl(q).includes('Play as Mandy') && rl(q).includes('New clothes for Lucia') && !rl(q).includes(OUT),'The card on, then Max everything: the look stays, no saved outfits for Lucia'); }
    { const q = await withLook('outfit_presets', 0), ask = [];
      check(q.root.querySelector('[data-preset="5"]')?.checked && rl(q).includes('Workout') && !note(q),'Control: Workout is picked for Lucia, no note');
      q.sandbox.confirm = m=>{ ask.push(m); return false; }; q.click(card);
      check(ask.length === 1 && ask[0].includes('The saved outfit picks and “Wear it now” you made for Lucia are taken out of this edit') && ask[0].includes('They come back when you turn this card off again.') && ask[0].endsWith('Turn it on?') && rl(q).includes('Workout') && !rl(q).includes('Play as Mandy'),'The card with saved outfits picked: the question says they are taken out; no keeps them');
      q.sandbox.confirm = m=>{ ask.push(m); return true; }; q.click(card); await flush();
      check(rl(q).includes('Play as Mandy') && !rl(q).includes('Workout') && deep(note(q)).includes('Mandy’s look is turned on for Lucia in this edit.') && !q.root.querySelector('[data-preset]') && !q.root.querySelector('[data-wear]'),'Yes takes them out, and a note stands in place of the outfit tiles');
      q.click('[data-action="presetWho"][data-who="1"]'); await settle(); check(!note(q),'Jason keeps his saved outfits: no note for him');
      q.click('[data-action="presetWho"][data-who="0"]'); await settle(); q.click(card); await settle();   // the card off again in the same edit
      check(ask.length === 2 && !rl(q).includes('Play as Mandy') && rl(q).includes('Workout') && q.root.querySelector('[data-preset="5"]')?.checked && !note(q),'The card turned off again: no question, the note goes, and Workout is picked again'); }
    { const q = await withLook('edit', 0), pressed = id=>q.root.querySelector(`[data-feature="${id}"]`)?.attrs['aria-pressed'] === 'true'; q.sandbox.confirm = ()=>true;
      q.click('[data-action="maxEverything"]'); await settle(); const before = rl(q);
      q.click(card); await settle(); check(pressed('playas') && pressed('wardrobe') && !rl(q).includes(OUT),'Max everything, then the card: Lucia’s saved outfits are taken out, All clothing stays pressed');
      q.click(card); await settle(); check(!pressed('playas') && pressed('wardrobe') && rl(q) === before,'The card off again: the Review is what Max everything made, saved outfits for Lucia and all'); }
    { const q = await withLook('edit', 0), pressed = id=>q.root.querySelector(`[data-feature="${id}"]`)?.attrs['aria-pressed'] === 'true'; q.sandbox.confirm = ()=>true;
      q.click(card); q.click('[data-action="maxEverything"]'); await settle(); check(pressed('wardrobe') && !rl(q).includes(OUT),'The card first, then Max everything: no saved outfits for Lucia');
      q.click(card); await settle(); check(!pressed('playas') && pressed('wardrobe') && rl(q).includes(OUT) && !rl(q).includes('Play as Mandy'),'The card off again with All clothing on: Lucia gets her saved outfits as that card fills them'); }
    { const q = await withLook('edit', 0), pressed = id=>q.root.querySelector(`[data-feature="${id}"]`)?.attrs['aria-pressed'] === 'true'; q.sandbox.confirm = ()=>true;
      q.click('[data-action="maxEverything"]'); await settle(); q.click(card); await settle();
      q.click('[data-action="toggleFeature"][data-feature="wardrobe"]'); await settle(); check(pressed('playas') && !pressed('wardrobe'),'All clothing can be turned off while the card is on');
      q.click(card); await settle(); check(!pressed('playas') && !pressed('wardrobe') && !rl(q).includes(OUT) && !rl(q).includes('New clothes for Lucia'),'All clothing turned off while the card was on: the card off again brings no saved outfits back'); }
    { const q = await withLook('clothing_names', 0), b = q.root.querySelector('#ward-search'); q.sandbox.confirm = ()=>true; b.value = 'crop top'; q.dispatch('input',b); q.click('[data-action="wardRowOpen"]'); await settle();
      const owned = e=>{ const box = q.root.querySelector(`[data-ward="${e.attrs['data-wearpiece']}"]`); return !!box && (box.disabled || 'disabled' in box.attrs); };   // a piece she owns: its clothes box is off
      const w = q.root.querySelectorAll('[data-wearpiece]').find(owned); w.checked = true; q.dispatch('change',w); await settle();
      check(rl(q).includes(OUT) && rl(q).includes('(worn)'),'Control: a piece of clothing she owns set to "Wear it now" is in Review');
      q.click(card); await settle(); check(rl(q).includes('Play as Mandy') && !rl(q).includes('(worn)') && q.root.querySelector('[data-action="wardClear"]'),'The card on: the worn piece is taken out, the clothes can still be cleared');
      q.click(card); await settle(); check(!rl(q).includes('Play as Mandy') && rl(q).includes(OUT) && rl(q).includes('(worn)'),'The card off again: the piece she owns is worn again');
      q.click(card); await settle(); q.click('[data-action="wardClear"]'); await settle(); q.click(card); await settle();
      check(!rl(q).includes('Play as Mandy') && !rl(q).includes('(worn)') && !rl(q).includes(OUT),'The clothes cleared while the card was on: the card off again does not wear the piece again'); }
    for (const how of ['its clothes box unticked', 'its row cleared']) {   // 2026-12-11 (fourth review): the kept worn piece must not come back without its clothes pick
      const q = await withLook('clothing_names', 0), b = q.root.querySelector('#ward-search'); q.sandbox.confirm = ()=>true; b.value = 'crop top'; q.dispatch('input',b); q.click('[data-action="wardRowOpen"]'); await settle();
      const w = q.root.querySelector('[data-wearpiece]'), id = w.attrs['data-wearpiece']; w.checked = true; q.dispatch('change',w); await settle();
      const worn = rl(q).includes('(worn)'); q.click(card); await settle();
      if (how === 'its row cleared') { q.click('[data-action="wardRowAdd"]'); await settle(); q.click('[data-action="wardRowClear"]'); } else { const box = q.root.querySelector(`[data-ward="${id}"]`); box.checked = false; q.dispatch('change',box); }
      await settle(); const mid = rl(q); q.click(card); await settle();
      check(worn && mid.includes('Play as Mandy') && !rl(q).includes('Play as Mandy') && !rl(q).includes('(worn)') && !rl(q).includes(OUT),`A piece set to "Wear it now", the card on, ${how}, the card off again: the piece is not worn`); }
    { const q = await withLook('outfit_presets', 1);
      check(deep(note(q)).includes('Lucia has Mandy’s look in this save. Saved outfits and “Wear it now” would mix Lucia’s own look into it') && !q.root.querySelector('[data-preset]') && q.root.querySelector('[data-action="presetTab"][data-tab="editor"]') && !rl(q).includes('Workout'),'A save with the look on: the note, no tiles, nothing picked; the Outfit editor tab stays'); }
    for (const v of [0, 1]) { const q = await withLook('clothing_names', v), b = q.root.querySelector('#ward-search'); b.value = 'crop top'; q.dispatch('input',b); q.click('[data-action="wardRowOpen"]');
      check(q.root.querySelectorAll('[data-ward]').length > 0 && (q.root.querySelectorAll('[data-wearpiece]').length > 0) === !v,v ? 'The look on: clothes can be added, none has "Wear it now"' : 'Control, the look off: clothes have "Wear it now"'); }
    // the Outfit studio's own "Wear it now" (ui/outfit-studio.js asks the page: host.canWear, and host.wearPieces = studioWear).
    // 5fad3a5b is the demo wardrobe's second piece (Sneakers, Style 1, colour 2): not owned, not worn
    for (const v of [0, 1]) { let host = null; const ask = [];
      const q = await withLook('edit', v, {owner:true}, x=>{ for (const f of ['outfit-stage.js','outfit-studio.js']) new vm.Script(fs.readFileSync(path.join(here,f),'utf8'),{filename:f}).runInContext(x.sandbox);
        const OS = x.sandbox.OutfitStudio; x.sandbox.OutfitStudio = {...OS, zone:hh=>{ host = hh; return OS.zone(hh); }}; });
      q.click('[data-action="edCat"][data-cat="clothing"]'); await settle(); q.click('[data-action="ostOpen"]'); await settle();
      const has = sel=>!!q.root.querySelector(sel), wearIt = async (n = 0)=>{ let r; try { r = await host.wearPieces(n, ['5fad3a5b']); } catch (e) { r = e; } host.render(); await settle(); return r; };   // the studio's own wear() draws the page again after the call
      const JAS = 'Saved outfits for Jason', jason = await wearIt(1);
      check(jason?.added === 1 && rl(q).includes(JAS) && !rl(q).includes(OUT),(v ? 'The look on' : 'The look off') + ': a piece worn for Jason through the studio is in Review');
      const got = await wearIt();
      if (v) { check(!has('[data-action="ostWear"]') && has('[data-action="ostSaveOpen"]') && !host.canWear(0) && host.canWear(1) && String(got?.detail).startsWith('Lucia has Mandy’s look in this save.') && !rl(q).includes(OUT) && rl(q).includes(JAS),'The look on: the Outfit studio has no "Wear it now" for Lucia (Save stays), the page refuses the call and says why, nothing is picked for her; Jason’s piece stays'); continue; }
      check(has('[data-action="ostWear"]') && has('[data-action="ostSaveOpen"]') && host.canWear(0) && got?.added === 1 && rl(q).includes(OUT) && rl(q).includes('Sneakers · Style 1 · colour 2 (worn)'),'Control, the look off: the Outfit studio has "Wear it now", and a piece worn through it is in Review');
      q.sandbox.confirm = m=>{ ask.push(m); return true; }; q.click(card); await settle();   // the look turned on in this edit, the studio still open
      const late = await wearIt();
      check(ask.length === 1 && ask[0].includes('you made for Lucia are taken out of this edit') && rl(q).includes('Play as Mandy') && !rl(q).includes(OUT) && rl(q).includes(JAS),'The card turned on after a studio piece was worn: the question says so, Lucia’s piece is taken out, Jason’s stays');
      check(!has('[data-action="ostWear"]') && has('[data-action="ostSaveOpen"]') && !host.canWear(0) && String(late?.detail).startsWith('Mandy’s look is turned on for Lucia in this edit.') && !rl(q).includes(OUT) && rl(q).includes(JAS),'The card on: the studio loses "Wear it now" (Save stays), and the page refuses the call');
      q.click(card); await settle();
      check(!rl(q).includes('Play as Mandy') && rl(q).includes(OUT) && rl(q).includes('Sneakers · Style 1 · colour 2 (worn)') && rl(q).includes(JAS) && has('[data-action="ostWear"]') && host.canWear(0),'The card off again: Lucia’s studio piece is worn again, the studio has "Wear it now" back'); } }
  // saved picks (a preload kept in this browser) never turn it on: it has no way back, so it is always a click on this save
  { const stored = new Map([['axo.preloads', JSON.stringify([{id:'t1',name:'T',money:null,cash:[null,null],features:['playas','skills','health','focus'],garage:[],veh:[],guns:[]}])]]);
    const q = createHarness(true, stored); q.scenario('edit');
    const qf = id => q.root.querySelector(`[data-feature="${id}"]`), qon = id => qf(id)?.attrs['aria-pressed'] === 'true';
    const control = ['skills','health','focus'].filter(id=>qf(id) && !('disabled' in qf(id).attrs));
    let asked2 = 0; q.sandbox.confirm = ()=>{ asked2++; return true; };
    check(control.length > 0 && qf('playas') && !('disabled' in qf('playas').attrs) && !qon('playas') && control.every(id=>!qon(id)),'Saved picks: before, the card and a control card are there and off');
    q.dispatch('click', new Element('button',{'data-action':'preloadUse','data-id':'t1'},q.doc)); await flush(); await flush();
    check(control.length > 0 && control.every(qon),'Saved picks: the other cards of the saved picks are turned on (so the picks were really loaded)');
    check(!qon('playas') && asked2 === 0 && !deep(q.doc.getElementById('review-list')).includes('Play as Mandy'),'Saved picks never turn Play as Mandy on, and ask nothing'); }
  // a build whose scan has no Play as row (the users' builds, for now): no card, no group, nothing in the Review
  { const q = createHarness(false); await flush();
    const st = JSON.parse(JSON.stringify(q.sandbox.SaveDemo.create('edit').state)); let had = 0;
    for (const sl of st.slots) { const n = (sl.items || []).length; sl.items = (sl.items || []).filter(i=>i.kind !== 'playas'); had += n - sl.items.length; }
    q.sandbox.fetch = async(url,options = {})=>options.method === 'POST' ? {ok:true,json:async()=>({})} : {ok:true,json:async()=>JSON.parse(JSON.stringify(st))};
    await q.timeouts.pop().fn(); await flush();
    check(had === 2 && q.doc.getElementById('ecat-pane-character') && !q.doc.getElementById('xpack-character') && !q.root.querySelector('[data-feature="playas"]') && q.doc.getElementById('ecat-pane-character').querySelector('[data-feature="health"]'),'No Play as row in the scan: no group and no card in Character & Skills; the other cards are there');
    q.click('[data-action="maxEverything"]'); await flush();
    { const l = deep(q.doc.getElementById('review-list')); check(l.includes('999,999,999') && !l.includes('Play as Mandy'),'No Play as row: Max everything fills the Review, with nothing of it'); } }
  // the error texts: every language has them, translated
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) { const T = h.sandbox.UI_COPY[lang];
    check(['save_playas_layout','save_playas_with_outfits','save_playas_verify_failed','save_playas_unknown','save_playas_look_on'].every(k=>typeof T.errors[k] === 'string' && T.errors[k].trim() && T.errors[k].includes('Play as Mandy') && (lang === 'en' || T.errors[k] !== EN.errors[k])),`${lang}: the Play as Mandy error texts are there and translated`); }
  check(EN.errors.save_playas_with_outfits === '“Play as Mandy” cannot go into one save together with saved outfits or “Wear it now” for Lucia. Turn one of them off and prepare again. Nothing was changed.' && EN.errors.save_playas_layout === 'This save keeps Lucia’s look in a way “Play as Mandy” does not know. Nothing was changed.' && EN.errors.save_playas_look_on === 'Lucia has the “Play as Mandy” look in this save. Saved outfits and “Wear it now” would mix her own look into it, so they are off for her here. Nothing was changed.','Play as Mandy error texts in English, as written');
  // About & credits has no line for it (the owner, 2026-12-11: "We don't credit anyone"), in the users' and the owner's build
  h.scenario('about');
  { const a = deep(h.root.querySelector('.main-card')); check(a.includes('Exploration pack (Trial)') && !a.includes('Mandy'),'About, a users’ build: the credits are drawn, with no line for Play as Mandy'); }
  { const a = deep((await withLook('about', 0, {owner:true})).root.querySelector('.main-card')); check(a.includes('Exploration pack (Trial)') && !a.includes('Mandy'),'About, the owner’s build: no line for Play as Mandy either'); }
  // real transport (memory only): Prepare sends the usual 0 -> 1 row change, and nothing else
  const real = createHarness(false); await flush();
  const posts = [], server = real.sandbox.SaveDemo.create('edit').state;
  real.sandbox.fetch = async(url,options = {})=>{
    if (options.method === 'POST') { posts.push({url,body:JSON.parse(options.body || '{}')}); return {ok:true,json:async()=>url === '/api/patch' ? {job:server.job?.id || 'j-x'} : {}}; }
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
  };
  await real.timeouts.pop().fn();
  real.sandbox.confirm = ()=>true;
  real.click('[data-action="toggleFeature"][data-feature="playas"]');
  real.click('[data-action="patch"]'); await flush();
  { const patch = posts.find(p=>p.url === '/api/patch'), ch = patch && patch.body.changes.find(c=>c.src === 'playas');
    check(ch && ch.inv === 0 && ch.idx === 0 && ch.value === 0 && ch.newValue === 1 && Object.keys(ch).sort().join() === 'idx,inv,newValue,src,value','Prepare sends {src: playas, inv: 0, idx: 0, value: 0, newValue: 1}');
    check(patch && patch.body.changes.length === 1,'Play as Mandy alone: only its change goes'); }
  // 2026-12-11 real transport with the clothes lists served (memory only): what Prepare really sends for the card together
  // with Max everything (the checks further up read the Review list). The card takes exactly Lucia's saved-outfits change
  // out and adds its own; turned off again, the request is the one without the card
  const sendAfter = async clicks => { const r = createHarness(false); await flush();
    const D = r.sandbox.SaveDemo, srv = D.create('edit').state, sent = [];
    r.sandbox.fetch = async(url,options = {})=>{
      if (options.method !== 'POST') return {ok:true,json:async()=>JSON.parse(JSON.stringify(srv))};
      const body = JSON.parse(options.body || '{}'); sent.push({url,body});
      if (url === '/api/wardrobe_list') return {ok:true,json:async()=>({items:JSON.parse(JSON.stringify(D.wardrobe(body.inv, srv)))})};
      if (url === '/api/catalog') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.catalog(body.kind,body.inv,'edit',srv.policy)))};
      return {ok:true,json:async()=>url === '/api/patch' ? {job:srv.job?.id || 'j-x'} : {}}; };
    await r.timeouts.pop().fn(); r.sandbox.confirm = ()=>true;
    for (const c of clicks) { r.click(c); for (let k = 0; k < 24; k++) await flush(); }
    r.click('[data-action="patch"]'); for (let k = 0; k < 6; k++) await flush();
    return sent.find(x=>x.url === '/api/patch')?.body.changes || null; };
  { const MAX = '[data-action="maxEverything"]', CARD = '[data-action="toggleFeature"][data-feature="playas"]';
    const norm = list=>JSON.stringify(list.map(c=>JSON.stringify(c)).sort()), outfit = c=>c.src === 'preset' || c.src === 'outfitwear';
    const plain = await sendAfter([MAX]), on = await sendAfter([MAX, CARD]), off = await sendAfter([MAX, CARD, CARD]), first = await sendAfter([CARD, MAX]);
    check(plain && plain.some(c=>c.src === 'preset' && c.inv === 0 && c.pick.length) && plain.some(c=>c.inv === 1 && (c.src === 'garment' || c.src === 'wardrobe')) && !plain.some(c=>c.src === 'playas'),'Control, real transport: Max everything sends a saved-outfits change for Lucia, and clothes for Jason (his outfit slots are full in this save)');
    check(plain && on && !on.some(c=>outfit(c) && c.inv === 0) && on.filter(c=>c.src === 'playas').length === 1 && norm(on.filter(c=>c.src !== 'playas')) === norm(plain.filter(c=>!(outfit(c) && c.inv === 0))),'Max everything, then the card: Prepare sends the card’s change and no saved-outfits change for Lucia; everything else is as without the card, Jason’s changes too');
    check(plain && off && norm(off) === norm(plain),'Max everything, the card on, the card off again: Prepare sends exactly what it sends without the card');
    check(on && first && norm(first) === norm(on),'The card first, then Max everything: the same request'); }
  console.log('PASS: 2026-12-10 Play as an NPC (Trial): own group in Character & Skills, the Play as Mandy card with her picture on it (2026-12-11), its question, Max everything and saved picks leave it off, Review, a save that has the look, no card without the row, the Outfit studio’s “Wear it now”, the card turned off again, Jason’s picks, the 0 -> 1 change, what Prepare sends with Max everything, errors, no line in About & credits.');
}
function createHarness(mock = true, storage = new Map(), failStartup = false, query = '') {
  const doc = {activeElement:null,title:'',documentElement:new Element('html')};
  const root = new Element('div',{id:'app'},doc);
  doc.getElementById = id=>id === 'app' ? root : root.querySelector('#'+id);
  doc.querySelector = s=>root.querySelector(s);
  let fetches = [], intervals = [], timeouts = [], now = 1795400000000;
  const sandbox = {localStorage:{getItem:k=>storage.get(k) ?? null,setItem:(k,v)=>storage.set(k,v)},navigator:{language:'zh-CN'},confirm:()=>true,document:doc,location:{search:mock ? '?mock=1' + query : query.replace('&','?')},URLSearchParams,AbortSignal,console,
    Date:class extends Date { static now() { return now; } },
    setTimeout:(fn,ms)=>{timeouts.push({fn,ms});},setInterval:(fn,ms)=>{intervals.push({fn,ms});},
    fetch:async(url,options = {})=>{
      fetches.push({url,options});
      if (mock) throw new Error('NETWORK FORBIDDEN IN MOCK');
      assert.equal(options.method || 'GET','GET','No POST allowed during selftest');
      if (failStartup) throw new Error('Simulated startup failure');
      return {ok:true,json:async()=>sandbox.SaveDemo.create('edit').state};
    },addEventListener:(type,fn)=>{ (winListeners[type] ||= []).push(fn); }
  };
  const winListeners = {};
  sandbox.window = sandbox;
  const context = vm.createContext(sandbox);
  for (const file of ['i18n.js','locales.js','ps5-paths.js','mock.js','completion.js','app.js']) new vm.Script(fs.readFileSync(path.join(here,file),'utf8'),{filename:file}).runInContext(context);
  function dispatch(type,target,extra = {}) { assert.ok(target,`Missing ${type} target`); if (target.disabled && type === 'click') return; for (const fn of root.listeners[type] || []) fn({target,preventDefault(){},...extra}); }
  function scenario(id) { const select = doc.getElementById('scenario'); select.value = id; dispatch('change',select); }
  function language(id) { const select = doc.getElementById('language'); select.value = id; dispatch('change',select); }
  const click = selector=>dispatch('click',root.querySelector(selector));
  return {sandbox,root,doc,fetches,intervals,timeouts,dispatch,scenario,language,click,storage,winListeners,advance:ms=>{now += ms;intervals.forEach(t=>t.fn());}};
}
// 0.8.8 (2026-12-10, the owner: "they have option to backup save and they can restore later", "better do 2 saves of ur
// progression so u swap it with one of them so u dont loose ur main save"): the spare save is picked by itself, the only
// or furthest save needs a tick, the Upload page says the own save is kept, My backups puts one back.
async function safeSwapChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const h = createHarness(), EN = h.sandbox.UI_COPY.en, A = 'sdimg_SAVEDATASARC0001', B = 'sdimg_SAVEDATASARC0002';
  const KEYS = ['ssTab','ssStep1','ssStep2','ssStep3','ssOneT','ssOneD','ssHow1','ssHow2','ssHow3','ssDownload','ssMany','ssManyD','ssSpare','ssPickT','ssPickD','ssShared','ssMost','ssLast','ssOld','ssNew','ssOldT','ssOldD','shJust','shFromF','shFromP','shPicked','shTap','shHide','shOlder','shBrowse','shBrowseD','shPs5D','shUser','shKinds','shNewest','shPrev','shPhotoTip','shSaved','ssMainT','ssSure','ssKeptT','ssKeptD','bkT','bkD','bkEmpty','bkEmptyD','bkPut','bkInto','bkGo','bkNote','bkNeed','bkEdited','bkBefore','bkOthers','bkReady','cmAutoT','cmGetNote'];
  const marks = s => (s.match(/\{\w+\}/g) || []).sort().join();
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    const T = h.sandbox.UI_COPY[lang];
    check(KEYS.every(k=>T[k] && (lang === 'en' || T[k] !== EN[k]) && marks(T[k]) === marks(EN[k])) && ['backup_failed','backup_gone','save_download_old'].every(k=>T.errors[k] && (lang === 'en' || T.errors[k] !== EN.errors[k])), `${lang}: Safe swap copy translated, with the same {marks}`);
  }
  const before = h.fetches.length, get = (r = h) => r.root.querySelector('[data-action="cmGet"]');
  const tick = (r, on) => { const b = r.root.querySelector('#ss-sure'); b.checked = on; r.dispatch('change', b); };
  // two saves, 57% and 100%: the spare (57%) is picked, the 100% one is the main save
  h.scenario('community_item'); await flush();
  check(h.root.querySelector(`.cm-slot[data-slot="${A}"]`).attrs['aria-checked'] === 'true' && deep(h.root.querySelector(`.cm-slot[data-slot="${A}"]`)).includes(EN.ssSpare)
    && deep(h.root.querySelector(`.cm-slot[data-slot="${B}"]`)).includes(EN.ssMost) && deep(h.root.querySelector(`.cm-slot[data-slot="${B}"]`)).includes(EN.ssLast) && get().attrs['data-slot'] === A && !get().disabled && !h.root.querySelector('#ss-sure'), 'Safe swap: the spare save is picked, the main one is marked');
  check(h.root.querySelectorAll('.ss-steps li').length === 3, 'Safe swap: three steps are shown');
  check(deep(h.root.querySelector('.ss-old')).includes('Fresh Start') && deep(h.root.querySelector('.ss-new')).includes('Lucia 100%'), 'Safe swap: it shows what goes and what comes');
  h.click(`[data-action="cmSlot"][data-slot="${B}"]`); await flush();
  check(deep(h.root.querySelector('.ss-old')).includes('Back to the Coast'), 'Safe swap: the picture follows the pick');
  check(get().disabled && h.root.querySelector('#ss-sure') && deep(h.root.querySelector('.ss-warn')).includes(EN.ssMainT), 'Safe swap: the main save needs a tick first');
  check(!h.root.querySelector('.ss-tip'), 'Safe swap: no "we picked the spare one" beside an important save');
  tick(h, true); check(!get().disabled, 'Safe swap: ticked, it can go');
  h.click(`[data-action="cmSlot"][data-slot="${A}"]`); h.click(`[data-action="cmSlot"][data-slot="${B}"]`);
  h.click('[data-action="cmClose"]'); h.click('[data-action="cmOpen"][data-id="c0ffee000002"]'); await flush(); await flush();
  h.click(`[data-action="cmSlot"][data-slot="${B}"]`);
  check(get().disabled, 'Safe swap: a tick counts for that shared save only, never for another one');
  // one save: the help, and a tick
  h.scenario('community_one'); await flush();
  check(h.root.querySelectorAll('.cm-slot').length === 1 && deep(h.root.querySelector('.ss-tip')).includes(EN.ssOneT) && h.root.querySelectorAll('.ss-tip li').length === 3
    && h.root.querySelector('.ss-tip [data-action="cmDownload"][data-to="get"]') && get().disabled, 'One save: it says how to make a second one, and Get waits for the tick');
  tick(h, true); check(!get().disabled, 'One save: ticked, it can go');
  tick(h, false); check(get().disabled, 'One save: the tick taken back, it waits again');
  // My backups
  h.scenario('community_backups'); await flush();
  check(h.root.querySelectorAll('.bk-row').length === 3 && h.root.querySelectorAll('.bk-list').length === 2 && deep(h.root.querySelector('.bk')).includes(EN.bkOthers) && deep(h.root.querySelector('.bk-row')).includes('Fresh Start')
    && !h.root.querySelector('[data-action="bkGo"]'), 'My backups: my saves first, other PS5 users apart');
  h.click('[data-action="bkPut"]'); await flush();
  check(h.root.querySelector('[data-action="bkGo"]').attrs['data-slot'] === A && h.root.querySelectorAll('.bk-row .cm-slot').length === 2, 'My backups: Put it back offers the save it came from');
  h.click('[data-action="bkPut"]'); check(!h.root.querySelector('[data-action="bkGo"]'), 'My backups: Cancel closes it');
  h.click('[data-action="bkPut"]'); h.click('[data-action="bkGo"]'); await flush();
  check(!h.root.querySelector('.bk') && h.root.querySelectorAll('.toast').some(x=>deep(x).includes(EN.bkReady)), 'My backups: Restore goes on to the Upload steps');
  check(h.fetches.length === before, 'Safe swap demo: no request at all');
  // the real transport
  const sent = [], r = createHarness(false); await flush();
  let server = r.sandbox.SaveDemo.create('edit').state, fail = null;
  r.sandbox.fetch = async(url, options = {}) => {
    if (options.method === 'POST') { const a = url.replace('/api/',''), body = JSON.parse(options.body || '{}'); sent.push({a, body});
      if (a === 'backup_restore') return fail || {ok:true,json:async()=>({job:7})};
      if (a === 'comm_list' || a === 'backups' || a === 'comm_comments') return {ok:true,json:async()=>JSON.parse(JSON.stringify(h.sandbox.SaveDemo.community(a, body)))};
      return {ok:true,json:async()=>({job:8})}; }
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
  };
  const poll = async() => { await r.timeouts.pop().fn(); await flush(); await flush(); };
  await poll();
  r.click('#nav-community'); await flush(); await flush();
  r.click('[data-action="cmTab"][data-k="back"]'); await flush(); await flush();
  check(sent.filter(x=>x.a === 'backups').length === 1 && r.root.querySelectorAll('.bk-row').length === 3, 'Real: My backups posts /api/backups once');
  r.click('[data-action="bkPut"]'); r.click(`[data-action="bkSlot"][data-slot="${B}"]`);
  check(r.root.querySelector('[data-action="bkGo"]').disabled, 'Real: putting a backup over the furthest save needs the tick too'); tick(r, true); r.click('[data-action="bkGo"]'); await flush(); await flush();
  const b = sent.filter(x=>x.a === 'backup_restore');
  check(b.length === 1 && JSON.stringify(b[0].body) === JSON.stringify({id:'20261209-201500-sdimg_SAVEDATASARC0001-aaaa000001',slot:B}), 'Real: Restore posts /api/backup_restore {id, slot} once');
  // which save can go: the engine's note about an earlier shared save, the only own game, two important ones, an old download
  const look = async(change) => { const st = r.sandbox.SaveDemo.create('community_item').state; change(st.slots.find(x=>x.file === A), st.slots.find(x=>x.file === B), st); server = st; await poll(); };
  const pickNow = () => r.root.querySelector('.cm-slot[aria-checked="true"]')?.attrs['data-slot'], chip = f => deep(r.root.querySelector(`.cm-slot[data-slot="${f}"]`));
  await look(()=>{}); r.click('#nav-community'); await flush(); await flush(); r.click('[data-action="cmTab"][data-k="get"]'); await flush(); await flush();
  r.click('[data-action="cmOpen"][data-id="c0ffee000001"]'); await flush(); await flush();
  await look((a,b)=>{ a.progress = 40; b.progress = 100; b.took = 'Lucia 100%'; b.gameSaved = a.gameSaved + 999; });
  check(pickNow() === B && chip(B).includes(EN.ssShared) && !chip(A).includes(EN.ssSpare) && !r.root.querySelector('#ss-sure') && !get(r).disabled, 'A shared 100% save from before: it is the one that goes, my 40% game is never called spare');
  r.click(`[data-action="cmSlot"][data-slot="${A}"]`);
  check(get(r).disabled && r.root.querySelector('#ss-sure'), 'My only own game beside a shared one: needs the tick');
  r.click(`[data-action="cmSlot"][data-slot="${B}"]`);
  await look((a,b)=>{ a.progress = 57; b.progress = 100; a.gameSaved = b.gameSaved + 999; });
  check(chip(A).includes(EN.ssLast) && chip(B).includes(EN.ssMost) && !chip(A).includes(EN.ssSpare) && deep(r.root.querySelector('.ss-tip')).includes(EN.ssPickT) && get(r).disabled, 'One is played last, one is furthest: it asks, it does not guess');
  await look((a)=>{ a.progress = null; });
  check(!chip(A).includes(EN.ssSpare), 'A save with no known progress is never called spare');
  await look((a,b)=>{ a.progress = 40; b.progress = 100; b.tookWas = 'Lucia 100%'; b.gameSaved = a.gameSaved + 999; });
  check(!chip(A).includes(EN.ssSpare) && !chip(B).includes(EN.ssSpare) && !chip(B).includes(EN.ssShared) && pickNow() === B && get(r).disabled, 'A shared save I played on in: my 40% game is still never called spare, it asks');
  // a Friend's code: the same rules
  await look((a,b,st)=>{ st.downloadOld = true; });
  check(!get(r), 'Old download: no Get');
  r.click('[data-action="cmClose"]'); r.click('[data-action="closeView"]'); r.click('#nav-friends'); await flush(); r.click('[data-action="frMode"][data-k="get"]'); await flush();
  { const c = r.root.querySelector('#fr-code'); c.value = 'ABCD2345'; r.dispatch('input', c); }
  check(r.root.querySelector('[data-action="frImport"]').disabled && r.root.querySelector('#cm-getbox').querySelector('[data-action="cmDownload"][data-to="friends"]'), 'Friend code, old download: download again first');
  await look((a,b)=>{ a.gameSaved = b.gameSaved + 999; });
  check(r.root.querySelector('[data-action="frImport"]').disabled && r.root.querySelector('#ss-sure'), 'Friend code: an important save needs the tick');
  tick(r, true); check(!r.root.querySelector('[data-action="frImport"]').disabled, 'Friend code: ticked, it can go');
  r.click('[data-action="frHome"]'); r.click('[data-action="closeView"]');
  r.click('#nav-community'); await flush(); await flush(); r.click('[data-action="cmOpen"][data-id="c0ffee000001"]'); await flush(); await flush();
  await look((a,b,st)=>{ st.downloadOld = true; });
  check(!get(r) && deep(r.root.querySelector('#cm-getbox')).includes(EN.ssOldT) && r.root.querySelector('#cm-getbox').querySelector('[data-action="cmDownload"][data-to="get"]'), 'After an Upload or hours later: download again first');
  r.click('[data-action="cmClose"]'); r.click('[data-action="closeView"]');
  // the Upload page says the own save is kept, with the way to it; not for a backup put back
  server = r.sandbox.SaveDemo.create('upload').state; server.slots.forEach(s=>{ delete s.swappedFrom; });   // only the swap below
  Object.assign(server.slots[0],{modified:true,changes:[{kind:'swap',from:0,to:1}],swappedFrom:{user:'Community: X',subtitle:'X',file:'SARC0001',progress:100}});
  await poll();
  check(r.root.querySelector('#deleted') && deep(r.root.querySelector('.ss-kept')).includes(EN.ssKeptT) && r.root.querySelector('.ss-kept [data-action="bkOpen"]'), 'Upload: says the own save is kept, with My backups');
  r.click('.ss-kept [data-action="bkOpen"]'); await flush(); await flush();
  check(r.root.querySelector('.bk') && r.root.querySelectorAll('.bk-row').length === 3, 'Upload: My backups opens from there');
  server = JSON.parse(JSON.stringify(server)); server.slots[0].swappedFrom.user = 'your backup';
  r.click('[data-action="closeView"]'); await poll();
  check(r.root.querySelector('#deleted') && !r.root.querySelector('.ss-kept'), 'Upload: no such line for a backup put back');
  // the free app: My backups opens with no sign-in (they are on this PC)
  server = {...r.sandbox.SaveDemo.create('edit').state,commLogin:true,commUser:null}; await poll();
  r.click('#nav-community'); await flush();
  r.click('[data-action="cmTab"][data-k="get"]'); await flush();
  check(r.root.querySelector('#cm-user') && !r.root.querySelector('.bk'), 'Free app: Get asks for the sign-in');
  r.click('[data-action="cmTab"][data-k="back"]'); await flush(); await flush();
  check(!r.root.querySelector('#cm-user') && r.root.querySelectorAll('.bk-row').length === 3, 'Free app: My backups needs no sign-in');
  // an editor restart: the engine does not know what came in: no promise about a copy
  server = r.sandbox.SaveDemo.create('upload').state; server.slots.forEach(s=>{ delete s.swappedFrom; }); Object.assign(server.slots[0],{modified:true,changes:[],swappedFrom:{}});
  r.click('[data-action="closeView"]'); await poll();
  check(r.root.querySelector('#deleted') && !r.root.querySelector('.ss-kept'), 'Upload: no promise when it is not known what was replaced');
  // another PS5 user: whose backups are mine is asked again
  { server = r.sandbox.SaveDemo.create('edit').state; await poll(); r.click('#nav-community'); await flush(); r.click('[data-action="cmTab"][data-k="back"]'); await flush(); await flush();
    const n = sent.filter(x=>x.a === 'backups').length; server = JSON.parse(JSON.stringify(server)); server.user = {...server.user,id:'someone-else',name:'Other'}; await poll(); await flush();
    check(sent.filter(x=>x.a === 'backups').length === n + 1, 'My backups: another PS5 user: the list is asked again'); }
  // the pages: posters, facts, the live preview
  h.scenario('community'); await flush();
  check(h.root.querySelectorAll('.cm-poster').length === 6 && deep(h.root.querySelector('.cm-tile')).includes('58 cars') && !deep(h.root.querySelector('.cm-grid')).includes(EN.cmNoText), 'Get: every card says what is inside, also with no photo and no text');
  h.scenario('community_item'); await flush();
  check(h.root.querySelectorAll('.cm-facts li').length >= 4 && h.root.querySelector('.cm-cols .cm-side #cm-getbox') && h.root.querySelector('[data-action="cmJump"]'), 'A save: facts at a glance, Get beside the post');
  h.scenario('community_share'); await flush();
  check(deep(h.root.querySelector('.cm-prev')).includes('Lucia 100% + every car') && h.root.querySelector('.cm-prev .cm-tile').tag !== 'button', 'Share: the live preview of the card');
  { const ti = h.root.querySelector('#cm-title'); ti.value = 'My new title'; h.dispatch('input', ti); check(h.root.querySelector('.cm-prev .cm-title').textContent === 'My new title', 'Share: the preview follows the typing'); }
  check(deep(h.root.querySelector('.cm-src')).includes(EN.shSaved.replace('{time}','').trim()) && h.root.querySelector('.cm-src .cm-ring'), 'Share: a save shows its name, progress and saved time');
  // a download started from a shared save comes back to that shared save
  { const s2 = [], q = createHarness(false); await flush();
    let st = {...q.sandbox.SaveDemo.create('edit').state}; st.slots = st.slots.filter(x=>x.file !== B);
    q.sandbox.confirm = () => true;
    q.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') { const a = url.replace('/api/',''), body = JSON.parse(options.body || '{}'); s2.push(a);
        if (a === 'download') { st = {...st,job:{...st.job,id:51,kind:'download',status:'running',stage:'downloading',log:[]}}; return {ok:true,json:async()=>({job:51})}; }
        return {ok:true,json:async()=>JSON.parse(JSON.stringify(h.sandbox.SaveDemo.community(a, body) || {ok:true}))}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(st))};
    };
    const go = async() => { await q.timeouts.pop().fn(); await flush(); await flush(); };
    await go(); q.click('#nav-community'); await flush(); await flush();
    q.click('[data-action="cmOpen"][data-id="c0ffee000001"]'); await flush(); await flush();
    q.click('.ss-tip [data-action="cmDownload"]'); await flush(); await flush();
    check(s2.includes('download'), 'One save: Download from my PS5 starts the download');
    st = {...q.sandbox.SaveDemo.create('edit').state,job:{...st.job,status:'done',stage:'ready'}}; await go();
    check(q.root.querySelector('.cm-thread') && deep(q.root.querySelector('#cm-d-title')).includes('Lucia 100%') && q.root.querySelectorAll('.cm-slot').length === 2, 'After the download: back in that shared save, both saves to pick from'); }
  console.log('PASS: Safe swap (spare save picked, tick for the main or only save, own save kept, My backups, 10 languages).');
}

async function main() {
  const html = fs.readFileSync(path.join(here,'index.html'),'utf8');
  parse(html,null);
  check(!/https?:\/\/|@import|url\(/.test(html+fs.readFileSync(path.join(here,'styles.css'),'utf8')),'No external assets');
  // Page rules the Astra XO loader relies on as well: no "http" text in the page or its styles, pictures only as inline SVG
  // <image>, and the one state-poll setTimeout in app.js (everything else rides the existing render and tick).
  { const css = fs.readFileSync(path.join(here,'styles.css'),'utf8'), app = fs.readFileSync(path.join(here,'app.js'),'utf8');
    check(!/http/i.test(html + css),'No "http" text in index.html or styles.css');
    check(!/<img\b/i.test(html + app),'No <img> tags');
    check((app.match(/\bsetTimeout\s*\(/g) || []).length === 1,'app.js keeps exactly one setTimeout (the state poll)');
    // 0.6.4, the owner: "the circle around it is not rolling like before, it's full circle always". The download ring
    // (#pct-ring) gets its colour (gradient) and its fill (stroke-dasharray 100, stroke-dashoffset = 100 - percent) from
    // app.js; a stylesheet rule that sets stroke or stroke-dasharray on the shared class wins over those, so such rules
    // must stay inside their own box (Save Doctor: .doc-ring / .doc-monitor).
    const shared = [...css.replace(/\/\*[\s\S]*?\*\//g,'').matchAll(/([^{}]+)\{([^{}]*)\}/g)]
      .filter(m=>m[1].split(',').some(sel=>/(^|\s)\.ring-fg\b/.test(sel.trim()) && !/\.doc-(ring|monitor)\b/.test(sel)));
    check(shared.length > 0 && shared.every(m=>!/(^|;)\s*stroke(-dasharray|-dashoffset)?\s*:/.test(m[2])),'The download ring keeps its own colour and fill (no shared .ring-fg stroke / dasharray rule)', shared.map(m=>m[1].trim()).join(' | ')); }
  const h = createHarness();
  const scenarios = h.sandbox.SaveDemo.scenarios;
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    h.language(lang);
    for (const scene of scenarios.filter(s=>s.type === 'screen')) check(h.sandbox.UI_COPY[lang].scenarios[scene.id]?.length > 0,`${lang}/${scene.id}: translated scenario label`);
    for (const scene of scenarios) {
      h.scenario(scene.id);
      check(h.root.innerHTML.includes('id="screen-title"'),`${lang}/${scene.id}: screen rendered`);
      check(!h.root.innerHTML.includes('undefined'),`${lang}/${scene.id}: no missing copy`);
      check(h.doc.documentElement.lang === h.sandbox.UI_LANGUAGES[lang].locale,`${lang}: document language`);
      const ids = h.root.querySelectorAll('[id]').map(e=>e.id);
      check(ids.length === new Set(ids).size,`${scene.id}: unique element IDs`);
      for (const input of h.root.querySelectorAll('input')) check(input.attrs['aria-label'] || input.id === 'deleted' || h.root.querySelector(`[for="${input.id}"]`),`${scene.id}: input label`);
      if (h.root.querySelector('[data-action="trialZone"][aria-expanded="false"]')) {   // 0.5.1: the same checks with New features open
        h.click('[data-action="trialZone"]');
        const ids2 = h.root.querySelectorAll('[id]').map(e=>e.id);
        check(!h.root.innerHTML.includes('undefined') && ids2.length === new Set(ids2).size && h.doc.getElementById('tz-body'),`${lang}/${scene.id}: New features open: no missing copy, unique element IDs`);
        h.click('[data-action="trialZone"]');
      }
      if (scene.type === 'error') check(h.root.querySelector('[data-action="recover"]') && h.root.querySelector('#logs'),`${scene.id}: recovery and logs`);
      check(!h.root.querySelector('[data-action="togglePro"]') && !h.root.querySelector('[role="switch"]'),`${lang}/${scene.id}: no PS5 Pro mode switch`);
      if (['transferring','console_connected','unknown_progress'].includes(scene.id)) check(!h.root.querySelector('[data-action="cancel"]'),`${scene.id}: cancel hidden`);
      if (scene.id === 'need_power') check(h.root.querySelector('.power-layout') && h.root.querySelector('#page-content').attrs.inert !== undefined,'Power dialog and inert background');
      if (scene.id === 'upload') check(h.root.querySelector('[data-action="upload"]').disabled,'Upload requires deletion checkbox');
      if (scene.id.startsWith('subnet_')) {
        const warning = h.doc.getElementById('subnet-warning');
        check(!!warning === (scene.id !== 'subnet_unknown'),`${lang}/${scene.id}: subnet warning visibility`);
        if (warning) check(warning.querySelector('p').textContent === h.sandbox.UI_COPY[lang].subnetWarning,`${lang}: full subnet warning`);
      }
      check(h.fetches.length === 0,'Mock has zero requests');
    }
  }
  h.scenario('edit');
  check(h.doc.getElementById('language').value === 'ru','Language preserved');
  check(h.doc.getElementById('dd-save').attrs['data-value'] === 'sdimg_SAVEDATASARC0001','Numeric revision 102 selected over 99');
  // 0.8.5 (owner: "no packages ... categories from up ... you can max it, or choose what you want"): no tiers, no
  // preloads, no New features zone; one row of category tiles, each category with its own Get all switches (the old
  // Packages features) above its rows and tabs. Every category is in the page; only the open one shows.
  // 0.8.5 (owner, 2026-12-09: no Garage copies tab where the phone list is open): the Garage copies this basket adds, as the
  // review lists them (one line each, "<car> · Lucia’s garage")
  const allText = el => el ? el.textContent + ' ' + el.children.map(allText).join(' ') : '';
  const garageAdds = () => h.doc.getElementById('review-list').querySelectorAll('li').filter(li=>allText(li).includes('Lucia’s garage')).length;
  const gunBoxes = () => h.root.querySelectorAll('[data-gun]'), reviewHas = s => h.doc.getElementById('review-list').querySelectorAll('b').some(b=>b.textContent === s);
  const val = k => h.root.querySelector(`[data-money="${k}"]`)?.value;
  const reviewSays = s => h.doc.getElementById('review-list').querySelectorAll('span').some(x=>x.textContent.includes(s));
  const feat = id => h.root.querySelector(`[data-feature="${id}"]`), pressed = id => feat(id)?.attrs['aria-pressed'] === 'true';
  const paneOf = id => h.doc.getElementById('ecat-pane-' + id), shown = id => paneOf(id) && !('hidden' in paneOf(id).attrs);
  check(!h.root.querySelector('.tier-card') && !h.root.querySelector('.trial-zone') && !h.root.querySelector('.preloads') && !h.root.querySelector('[data-action="pickTier"]'),'0.8.5: no tiers, no preloads, no New features zone');
  check(h.root.querySelectorAll('[data-action="edCat"].ecat-tile').map(b=>b.attrs['data-cat']).join(',') === 'money,character,vehicles,weapons,clothing,tattoos,trophies,completion','0.8.5: the category tiles, in order (2026-12-10: Completion, the eighth)');
  check(h.doc.getElementById('cat-money').attrs['aria-selected'] === 'true' && shown('money') && ['character','vehicles','weapons','clothing','tattoos','trophies','completion'].every(c=>paneOf(c) && !shown(c)),'0.8.5: Money opens first; the other categories are in the page, hidden');
  check(paneOf('money').querySelector('[data-feature="money"]') && paneOf('character').querySelector('[data-feature="health"]') && paneOf('weapons').querySelector('[data-feature="weapons"]') && paneOf('weapons').querySelector('[data-feature="medals"]')
    && paneOf('clothing').querySelector('[data-feature="wardrobe"]') && paneOf('tattoos').querySelector('[data-feature="tattoos"]') && paneOf('trophies').querySelector('[data-feature="cheats"]') && paneOf('vehicles').querySelector('[data-feature="properties"]')
    && !feat('cars') && h.root.querySelectorAll('.feature').length === h.root.querySelectorAll('.ecat-feat').length,'0.8.5: each Get all switch in its own category (no car-filling switch: Vehicles has no Max)');
  h.click('[data-action="edCat"][data-cat="trophies"]');
  check(h.doc.getElementById('cat-trophies').attrs['aria-selected'] === 'true' && shown('trophies') && !shown('money'),'0.8.5: a tile opens its category and closes the one before');
  h.click('[data-action="edCat"][data-cat="money"]');
  check(h.root.querySelectorAll('.prop-row').length === 18 && h.root.querySelectorAll('.prop-pick').length === 6,'Garages & properties: all 18 garages listed, the 6 not owned can be picked');
  check(h.root.querySelectorAll('.up-row').length === 13 && h.root.querySelectorAll('.up-chip').length === 39 && h.root.querySelectorAll('[data-action="upPick"]').length === 19 && h.root.querySelectorAll('.have').length === 20 && h.root.querySelector('[data-action="upAll"]'),'Car upgrades: the 13 parked garage cars listed, 19 upgrades to pick, 20 shown as fitted, and Upgrade all parked cars');
  { const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : ''; const pf = h.root.querySelectorAll('.feature').find(f=>f.attrs['data-feature'] === 'profile' || f.querySelector('[data-feature="profile"]')); check(pf && pf.querySelector('.trial-chip') && dp(pf).includes('Lucia') && dp(pf).includes('Jason'), 'Criminal profile: its own toggle with a Trial chip, naming Lucia and Jason'); }
  { const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : ''; const tf = h.root.querySelectorAll('.feature').find(f=>f.attrs['data-feature'] === 'tracker' || f.querySelector('[data-feature="tracker"]')); check(tf && tf.querySelector('.trial-chip') && dp(tf).includes('Remove car trackers') && dp(tf).includes('1 car with a tracker (Dinka Chavos XS) → no tracker') && dp(tf).includes('1 car not in a garage or out with you: Save Doctor says what to do') && !dp(tf).includes('Advanced trackers removable'), 'Tracker removal: its own toggle with a Trial chip, naming the car it takes the tracker out of and the one it cannot'); }
  { const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : ''; const vf = h.root.querySelectorAll('.feature').find(f=>f.attrs['data-feature'] === 'variants' || f.querySelector('[data-feature="variants"]')); check(vf && dp(vf).includes('also fixes 1 other save of this account'), 'Weapon variants: says it also fixes the other save of this account that hides variants');
    check(vf && dp(vf).includes('Weapon variants + clothes shown in game') && dp(vf).includes('37 of the 130 variants you own are hidden') && dp(vf).includes('13 clothing items you own hidden in the wardrobe → shown'),
      '0.6.5 Weapon variants + clothes: names the 13 hidden clothing items next to the 37 variants'); }
  // 0.5.1 (owner: "when u finish main story you unlock cheat ... we can add this"): Cheats unlocked, its own trial toggle on
  // the "Cheat unlocks" record set only (30 of 62 in the demo save); All trophies writes the same set
  { const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : '', ch = () => h.root.querySelector('[data-feature="cheats"]');
    check(ch() && ch().querySelector('.trial-chip') && dp(ch()).includes('30 of 62 cheats unlocked now') && !reviewHas('62'),'Cheats unlocked: its own toggle with a Trial chip, 30 of 62 now');
    h.click('[data-action="toggleFeature"][data-feature="cheats"]');
    check(ch().matches('.on') && reviewHas('62') && !reviewHas('54') && !reviewHas('16'),'Cheats unlocked: only the Cheat unlocks set goes to 62');
    h.click('[data-action="toggleFeature"][data-feature="trophies"]'); h.click('[data-action="toggleFeature"][data-feature="cheats"]');
    check(!ch().matches('.on') && reviewHas('62') && reviewHas('54') && reviewHas('16'),'Cheats off while All trophies is on: the cheat set stays at 62');
    h.click('[data-action="toggleFeature"][data-feature="cheats"]'); h.click('[data-action="toggleFeature"][data-feature="trophies"]');
    check(ch().matches('.on') && reviewHas('62') && !reviewHas('54'),'All trophies off while Cheats is on: only the cheat set stays');
    h.click('[data-action="toggleFeature"][data-feature="cheats"]');
    check(!ch().matches('.on') && !reviewHas('62') && !reviewHas('54') && !reviewHas('16'),'Both off: the trophy sets are back to what the save has'); }
  // each switch alone: all of it in one click, off again puts the save's own values back
  h.click('[data-action="toggleFeature"][data-feature="weapons"]');
  check(gunBoxes().length === 6 && gunBoxes().every(b=>'checked' in b.attrs) && reviewHas('+5') && reviewHas('+3'),'All weapons: every weapon for both characters');
  h.click('[data-action="toggleFeature"][data-feature="weapons"]');
  check(gunBoxes().filter(b=>'checked' in b.attrs).length === 1 && !reviewHas('+5') && !reviewHas('+3'),'All weapons off: back to what the save has');
  h.click('[data-action="toggleFeature"][data-feature="ammo"]');
  check(val('ammotypes:1:0') === '21','Max ammo: all ammo types');
  check(val('fog:0:0') === '42' && val('inv:0:332') === '5,000' && val('inv:1:303') === '12,500' && val('inv:0:303') === '20,000','Other rows untouched: map, an unidentified item, cash');
  h.click('[data-action="toggleFeature"][data-feature="map"]');
  check(val('fog:0:0') === '888','Full map: revealed');
  h.click('[data-action="toggleFeature"][data-feature="money"]');
  check(val('inv:0:329') === '999,999,999' && pressed('money'),'Max money: BuckMe to the most one account holds (999,999,999)');
  h.click('[data-action="toggleFeature"][data-feature="money"]');
  check(val('inv:0:329') === '5,000','Max money off: BuckMe back to what the save has');
  check(val('health:0:0') === '130' && val('armour:0:0') === '0' && val('focus:0:0') === '50' && val('relationship:0:0') === '50','Character: left as it is until a switch is on');
  h.click('[data-action="toggleFeature"][data-feature="health"]'); h.click('[data-action="toggleFeature"][data-feature="focus"]');
  check(val('health:0:0') === '240' && val('armour:0:0') === '150' && val('armour:1:0') === '150' && val('focus:0:0') === '100' && val('focus:1:0') === '100','Health & armor, Focus: 240 health, full armor, full Focus meters');
  check(val('relationship:0:0') === '50' && !reviewHas('Clear') && !reviewHas('Remove') && val('collect:0:0') === '44','Relationship, record, scars and collectibles untouched');
  h.click('[data-action="toggleFeature"][data-feature="relationship"]'); h.click('[data-action="toggleFeature"][data-feature="collect"]');
  h.click('[data-action="toggleFeature"][data-feature="record"]'); h.click('[data-action="toggleFeature"][data-feature="clean"]');
  check(val('relationship:0:0') === '100','Hot Together: relationship to 100');
  check(val('collect:0:0') === '1,607' && reviewHas('1,607'),'All collectibles: every findable one (1,607)');
  check(reviewHas('Clear') && reviewHas('Remove'),'Record cleared, scars & grime removed');
  check(reviewSays('Hot Together'),'The review names the Hot Together level');
  check(!h.root.querySelector('[data-money="record:0:0"]') && !h.root.querySelector('[data-money="clean:0:0"]'),'Record and scars: no typed row');
  check(feat('record').querySelectorAll('small').some(x=>x.textContent.includes('10 deaths, 2 arrests')),'Record: the switch shows the deaths and arrests it clears');
  h.click('[data-action="toggleFeature"][data-feature="record"]');
  check(!reviewHas('Clear') && reviewHas('Remove'),'Record off: as the save has it, scars still removed');
  h.click('[data-action="toggleFeature"][data-feature="health"]');
  check(val('health:0:0') === '130' && val('armour:0:0') === '0' && val('armour:1:0') === '150' && val('focus:0:0') === '100','Health off: health and armor back, Focus meter stays full');
  // Max everything: every switch this save can still raise, every row to its most
  h.click('[data-action="maxEverything"]');
  check(val('inv:0:329') === '999,999,999' && pressed('money') && pressed('weapons') && pressed('health') && pressed('record') && pressed('trophies') && pressed('cheats') && reviewHas('Repair'),'Max everything: every switch on (the cars repair too)');
  check(feat('medals') && !pressed('medals'),'Max everything: Gold medals stay off (their trophy cannot be taken back)');
  check(gunBoxes().every(b=>'checked' in b.attrs) && garageAdds() === 2 && val('health:0:0') === '240' && val('relationship:0:0') === '100' && reviewHas('Clear') && reviewHas('Remove'),'Max everything: weapons, cars capped by the free spots, every character switch');
  check(!h.doc.getElementById('advanced').open,'Advanced collapsed by default');
  // Save Swap: list every downloaded save by PS5 user, pick one, swap it into this user's slot (then Upload as usual).
  check(!h.root.querySelector('[data-swap]') && h.root.querySelector('[data-action="swapLoad"]'),'Save Swap: list loads on demand');
  h.click('[data-action="swapLoad"]');
  const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : '';
  // 0.7.6, the owner: "i want only the ones i upload from folders and from my main ps5": other PS5 users are hidden
  check(h.root.querySelectorAll('[data-swap]').length === 1 && h.root.querySelector('[data-swap="demo-swap-3"]') && !h.root.querySelector('[data-action="swapUser"][data-user="Friend_99"]')
    && /(^| )on( |$)/.test(h.root.querySelector('.swx-cur[data-user="Player"]')?.attrs.class) && dp(h.root.querySelector('.swx-cur')).includes('My PS5 account'),'Save Swap 0.7.6: only my PS5 account (the one in use) shows, Friend_99 is hidden');
  h.click('[data-action="swapShowAll"]');
  check(h.root.querySelector('.sd-hidden') && dp(h.root.querySelector('.sd-hidden')).includes('1 other PS5 user is hidden') && h.root.querySelectorAll('.swap-drop .sd-row').length === 1 && !h.root.querySelector('[data-action="swapMine"]'),'Save Swap 0.7.6: the drop-down says how many PS5 users are hidden, and lists only mine');
  h.click('[data-action="swapHidden"]');
  check(h.root.querySelector('[data-action="swapMine"][data-user="Friend_99"]') && h.root.querySelector('.sd-mine-row [data-action="swapMine"][data-user="Player"]')?.textContent === 'Not mine','Save Swap 0.7.6: open it to mark which PS5 accounts are mine');
  h.click('[data-action="swapMine"][data-user="Friend_99"]');
  check(h.root.querySelectorAll('.swap-drop .sd-row').length === 2 && h.root.querySelector('.sd-mine-row [data-action="swapMine"][data-user="Friend_99"]')?.textContent === 'Not mine' && h.storage.get('axo.swapMine') === JSON.stringify(['Player','Friend_99']),'Save Swap 0.7.6: marked as mine, it shows (kept on this PC)');
  h.click('.sd-close');
  // 2026-12-05, the owner: only the source in use shows; the other users and folders wait behind "Show all"
  check(h.root.querySelectorAll('[data-swap]').length === 2 && h.root.querySelectorAll('.swap-chip').length === 1 && h.root.querySelector('[data-action="swapShowAll"]') && h.root.querySelector('.swap-guide'),'Save Swap: saves grouped by user (Friend_99 first: 2 saves), other sources hidden, a line says to pick one');
  h.click('[data-action="swapShowAll"]');
  check(h.root.querySelector('#swap-drop') && h.root.querySelectorAll('.swap-drop .sd-row').length === 2 && h.root.querySelector('.swap-drop .swap-tab-all') && h.root.querySelector('#swap-q'),'Save Swap: the drop-down lists every user and folder, All saves, and a search box');
  { const qb = h.root.querySelector('#swap-q'); qb.value = 'play'; h.dispatch('input',qb);
    const rows = h.root.querySelectorAll('.swap-drop .sd-row'); check(rows.filter(r=>!r.hidden).length === 1 && rows.find(r=>!r.hidden).dataset.user === 'Player','Save Swap: the search box filters the drop-down');
    qb.value = ''; h.dispatch('input',qb); }
  h.click('.sd-close'); check(!h.root.querySelector('#swap-drop'),'Save Swap: the x hides the drop-down again');
  h.click('[data-action="swapShowAll"]');
  check(h.root.querySelectorAll('.swap-pick .tag').map(e=>e.textContent).join() === '99.6%,66%','Save Swap: completion shown, most complete first');
  check(h.root.querySelectorAll('.swap-step').length === 2 && h.root.querySelectorAll('.swap-num').length === 2,'Save Swap: numbered Copy from and Into steps');
  check(!h.root.querySelector('[data-action="swap"]'),'Save Swap: nothing to swap until a save is picked');
  { const radio = h.root.querySelector('[data-swap="demo-swap-1"]'); radio.checked = true; h.dispatch('change',radio); }
  check(h.root.querySelector('[data-action="swap"]') && !h.root.querySelector('[data-action="swap"]').disabled && h.root.querySelector('.swap-go'),'Save Swap: picking a save offers the swap with a summary');
  h.click('[data-action="swapUser"][data-user="Player"]');
  check(h.root.querySelectorAll('[data-swap]').length === 1,'Save Swap: the user chips filter the list');
  { // 2026-12-05 (0.5.0), the owner: every save in the list has ⓘ info (a glowing card), ★ favorite, ✎ rename and 🗑 delete
    // (off this list only: Deleted puts it back). Everything is undone at the end, so the checks after this one see the list as before.
    const q = s => h.root.querySelector(s), qa = s => h.root.querySelectorAll(s), src = id => q(`[data-src="${id}"]`);
    check(qa('.swap-tools').length === 1 && q('[data-action="swapInfo"][data-id="demo-swap-3"]') && q('[data-action="swapFav"][data-id="demo-swap-3"]')
      && q('[data-action="swapRen"][data-id="demo-swap-3"]') && q('[data-action="swapDel"][data-id="demo-swap-3"]') && !q('.si-card'),'Save Swap list: each save has info, star, rename and delete; no card open');
    h.click('[data-action="swapInfo"][data-id="demo-swap-3"]');
    check(q('.si-card') && q('.si-card').attrs.role === 'dialog' && q('.si-ring') && q('.si-card .ss-box') && q('#si-title').textContent.includes('Fresh Start')
      && q('[data-action="swapInfoPick"]') && q('.si-scrim'),'info card: a dialog with the completion ring, the save’s name and what it holds');
    h.click('[data-action="swapInfoClose"]');
    check(!q('.si-card') && !q('.si-scrim'),'info card: Close takes it away');
    h.click('[data-action="swapFav"][data-id="demo-swap-3"]');
    check(q('[data-action="swapTab"][data-tab="fav"]') && src('demo-swap-3') && src('demo-swap-3').attrs['data-fav'] === '1' && q('.swap-tool').matches('.info'),'star: a favorite, and a Favorites tab appears');
    h.click('[data-action="swapTab"][data-tab="fav"]');
    check(qa('[data-swap]').length === 1 && q('[data-swap="demo-swap-3"]') && q('.swap-guide').matches('.fav'),'Favorites tab: the favorite saves of every user and folder');
    h.click('[data-action="swapRen"][data-id="demo-swap-3"]');
    check(q('#swap-ren') && !q('[data-swap="demo-swap-3"]') && q('[data-action="swapRenDone"]'),'rename: a name field in place of the card');
    q('#swap-ren').value = '  My   best run '; h.click('[data-action="swapRenDone"]');
    check(src('demo-swap-3').querySelector('.gun-name').textContent === 'My best run' && src('demo-swap-3').querySelector('.swap-src-game') && !q('#swap-ren'),'rename: the card shows the new name (spaces tidied) and the game’s name under it');
    h.click('[data-action="swapInfo"][data-id="demo-swap-3"]');
    check(q('#si-title').textContent.includes('My best run') && q('.si-game') && q('.si-card').matches('.fav'),'info card: his name, the game’s name and the star');
    h.click('[data-action="swapInfoClose"]');
    h.click('[data-action="swapRen"][data-id="demo-swap-3"]'); q('#swap-ren').value = ''; h.click('[data-action="swapRenDone"]');
    check(src('demo-swap-3').querySelector('.gun-name').textContent === 'Fresh Start' && !src('demo-swap-3').querySelector('.swap-src-game'),'rename: an empty name takes it off');
    h.click('[data-action="swapFav"][data-id="demo-swap-3"]');
    check(!q('[data-action="swapTab"][data-tab="fav"]') && q('[data-swap="demo-swap-3"]') && !src('demo-swap-3').attrs['data-fav'],'star again: not a favorite; with none left the Favorites tab goes');
    h.click('[data-action="swapDel"][data-id="demo-swap-3"]');
    check(!q('[data-swap="demo-swap-3"]') && q('[data-action="swapTab"][data-tab="del"]') && !q('[data-action="swapUser"][data-user="Player"]'),'delete: the save leaves the list (its user too, with no save left) and a Deleted tab appears');
    h.click('[data-action="swapTab"][data-tab="del"]');
    check(q('[data-action="swapRestore"][data-id="demo-swap-3"]') && !q('[data-swap]') && !q('[data-action="swapDel"]') && q('[data-action="swapRestoreAll"]'),'Deleted tab: the save with Restore; nothing there can be picked');
    h.click('[data-action="swapRestore"][data-id="demo-swap-3"]');
    check(!q('[data-action="swapTab"][data-tab="del"]') && q('[data-swap="demo-swap-3"]'),'Restore: back in the list; with none left the Deleted tab goes');
    h.click('[data-action="swapDelAll"][data-user="Player"]');
    check(q('[data-swap="demo-swap-3"]') && q('[data-action="swapDelAll"]').textContent.startsWith('Sure?'),'Delete all: the first click only asks');
    h.click('[data-action="swapDelAll"][data-user="Player"]');
    check(!q('[data-swap="demo-swap-3"]') && q('[data-action="swapTab"][data-tab="del"]'),'Delete all: the second click takes every save of that user off the list');
    h.click('[data-action="swapTab"][data-tab="del"]'); h.click('[data-action="swapRestoreAll"]');
    check(!q('[data-action="swapTab"][data-tab="del"]') && q('[data-swap="demo-swap-3"]'),'Restore all puts them back');
    // 0.5.6, the owner: "a loooot ... only the things we upload recently or we put as favorite can stay" (the demo saves
    // are from November 2026, so all are older than 7 days; a ★ one stays)
    h.advance(10 * 86400 * 1000);   // the test clock is 2026-11-23: ten days on, every demo save is older than 7 days
    h.click('[data-action="swapFav"][data-id="demo-swap-3"]');
    check(q('[data-action="swapClean"]') && /keep only ★ and the last 7 days \(3 older\)/.test(q('[data-action="swapClean"]').children.map(c=>c.textContent).join(' ')),'Clean up: offered, counts the older saves that are not ★');
    h.click('[data-action="swapClean"]');
    check(q('[data-action="swapClean"]').children.map(c=>c.textContent).join(' ').includes('Sure? Move 3 older saves') && !q('[data-action="swapTab"][data-tab="del"]'),'Clean up: the first click only asks');
    h.click('[data-action="swapClean"]');
    check(q('[data-action="swapTab"][data-tab="del"]') && !q('[data-action="swapUser"][data-user="Friend_99"]') && !q('[data-action="swapClean"]'),'Clean up: the second click moves every older, non-★ save to Deleted; the ★ one stays');
    h.click('[data-action="swapTab"][data-tab="del"]');
    check(q('[data-action="swapRestore"][data-id="demo-swap-1"]') && q('[data-action="swapRestore"][data-id="demo-swap-2"]') && q('[data-action="swapRestore"][data-id="demo-swap-4"]') && !q('[data-action="swapRestore"][data-id="demo-swap-3"]'),'Clean up: Deleted holds the three older saves, not the ★ one');
    h.click('[data-action="swapRestoreAll"]');
    check(!q('[data-action="swapTab"][data-tab="del"]'),'Clean up: Restore all puts them back');
    h.click('[data-action="swapTab"][data-tab="fav"]'); h.click('[data-action="swapFav"][data-id="demo-swap-3"]');
    if (!q('[data-action="swapUser"][data-user="Player"]')) h.click('[data-action="swapShowAll"]');
    h.click('[data-action="swapUser"][data-user="Player"]');
    check(q('[data-swap="demo-swap-3"]') && !q('[data-action="swapTab"][data-tab="fav"]'),'Clean up: back as before (no ★, Player\'s saves)');
    h.click('[data-action="swapInfo"][data-id="demo-swap-3"]'); h.click('[data-action="swapInfoPick"]');
    check(!q('.si-card') && 'checked' in q('[data-swap="demo-swap-3"]').attrs && q('[data-action="swap"]'),'info card: Pick this save picks it for the swap');
  }
  h.click('[data-action="ddToggle"][data-dd="save"]');
  h.click('[data-action="pickSlot"][data-value="sdimg_SAVEDATASARC0002"]');
  check(h.root.querySelector('.swap-done'),'Save Swap: a swapped save says what it holds now');
  h.click('[data-action="ddToggle"][data-dd="save"]');
  h.click('[data-action="pickSlot"][data-value="sdimg_SAVEDATASARC0001"]');
  check(!h.root.querySelector('.swap-done'),'Save Swap: no banner on a save that was not swapped');
  h.click('[data-action="resetAll"]');
  // Cars card: an owned car stays ticked and locked; Select all ticks only as many cars as there are free garage spots.
  // 0.8.5 (owner, 2026-12-09): the card shows on its own only where the phone list is closed (nothing released); with the
  // phone list open a free garage spot takes a Garage copy (the planner) instead
  h.scenario('user_locked');
  check(!h.root.querySelector('#veh-scooter') && h.root.querySelector('#pane-vehicles')?.querySelector('[data-car]'),'0.8.5: the Cars card where the phone list is closed');
  const carBoxes = () => h.root.querySelectorAll('[data-car]'), on = b => 'checked' in b.attrs, off = b => 'disabled' in b.attrs;
  check(carBoxes().length === 4 && carBoxes().filter(b=>on(b) && off(b)).length === 1,'Cars: the owned car is ticked and locked');
  h.click('[data-action="carsAll"]');
  check(carBoxes().filter(b=>on(b) && !off(b)).length === 2,'Cars: Select all ticks the 2 free garage spots');
  check(carBoxes().filter(b=>!on(b)).every(off),'Cars: no more cars than free spots');
  check(h.doc.getElementById('review-list').querySelectorAll('li').length >= 2,'Cars: review lists the added cars');
  h.click('[data-action="carsNone"]');
  check(carBoxes().filter(on).length === 1,'Cars: Clear unticks the cars it added');
  h.scenario('edit');
  check(!h.root.querySelectorAll('[data-car]').length && h.root.querySelector('#veh-scooter'),'0.8.5: with the phone list open, no Cars card: your app cars and your garages');
  check(h.root.innerHTML.includes('Documents › GTA VI Saves › 2026-11-28 16-26 - Player') && h.root.querySelector('[data-action="open_export"]'),'Download copies: folder shown with Open folder');
  h.click('[data-action="rowMax"][data-key="fog:0:0"]');
  check(h.root.querySelector('[data-money="fog:0:0"]').value === '888','Map: row Max reveals every region');
  h.click('[data-action="rowMax"][data-key="wardrobe:0:0"]');
  check(h.root.querySelector('[data-money="wardrobe:0:0"]').value === '2,060','Wardrobe: row Max unlocks every item');
  // Armory: weapons per character and class; owned ones locked; add per class, one by one, per character or for both.
  check(gunBoxes().length === 6 && gunBoxes().filter(b=>'disabled' in b.attrs && 'checked' in b.attrs).length === 1,'Armory: Lucia’s 6 weapons, the owned one ticked and locked');
  h.click('[data-action="armoryClass"][data-cls="Pistols"]');
  check(gunBoxes().length === 2,'Armory: the class filter shows only pistols');
  h.click('[data-action="gunsAdd"][data-scope="shown"]');
  check(gunBoxes().every(b=>'checked' in b.attrs) && reviewHas('+1'),'Armory: Add all pistols ticks the one missing pistol');
  h.click('[data-action="armoryWho"][data-who="1"]');
  check(gunBoxes().length === 4 && h.root.querySelectorAll('.class-chip').length === 5,'Armory: Jason’s 4 weapons in 4 classes, filter back to All');
  const gunBox = gunBoxes().find(b=>!('checked' in b.attrs)); gunBox.checked = true; h.dispatch('change',gunBox);
  check(gunBoxes().filter(b=>'checked' in b.attrs).length === 2,'Armory: ticking one weapon adds just that one');
  h.click('[data-action="gunsAdd"][data-scope="both"]');
  check(reviewHas('+5') && reviewHas('+3'),'Armory: Add all for both ticks every missing weapon');
  h.click('[data-action="gunsClear"]');
  check(!reviewHas('+5') && !reviewHas('+3') && !reviewHas('+1'),'Armory: Clear unticks every weapon it added');
  check(!h.root.querySelector('[data-action="patch"]').disabled,'Changed values enable patch');
  let input = h.root.querySelector('[data-money]');
  for (const invalid of ['-1','2,147,483,648','1.5','abc','']) {
    input.value = invalid; h.dispatch('input',input);
    check(input.attrs['aria-invalid'] === 'true' && h.root.querySelector('[data-action="patch"]').disabled,`Reject ${invalid}`);
  }
  input.value = '12345'; input.focus(); input.setSelectionRange(2,2); h.dispatch('input',input);
  h.language('zh');
  check(h.root.querySelector('[data-money]').value === '12345','Language switch preserves draft');
  check(h.doc.activeElement.id === input.id && h.doc.activeElement.selectionStart === 2,'Preserves focus and caret');
  h.click('[data-action="patch"]');
  check(h.doc.getElementById('scenario').value === 'patching','Mock patch is simulated');
  h.scenario('upload'); check(h.root.querySelector('.swap-upload'),'Upload page says which save a swap replaces');
  { // 2026-12-07 Trial (owner copy): send only the changed saves; the rest greyed, not clickable, stays on the PS5
    const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : '';
    const sw = h.root.querySelector('#upload-only-on');
    check(sw && !('checked' in sw.attrs) && !h.root.querySelector('.uo-list'), 'Upload only changed: a Trial switch, off at first, no list');
    sw.checked = true; h.dispatch('change', sw);
    const go = h.root.querySelectorAll('.uo-go'), stay = h.root.querySelectorAll('.uo-stay');
    const slots = h.sandbox.SaveDemo.create('upload').state.slots;
    check(go.length === slots.filter(x=>x.modified).length && stay.length === slots.length - go.length && go.length > 0 && stay.length > 0,
          'Upload only changed: changed saves lit (Sent), the others greyed (Stays on PS5)', go.length + '/' + stay.length);
    check(stay.every(x=>x.getAttribute('aria-disabled') === 'true' && !x.querySelector('input,button')), 'Upload only changed: the other saves cannot be clicked');
    check(dp(h.root).includes('I deleted only these saves on my PS5'), 'Upload only changed: step 1 says delete only those saves');
    const s2 = h.root.querySelector('#upload-only-on'); s2.checked = false; h.dispatch('change', s2);
    check(!h.root.querySelector('.uo-list') && !dp(h.root).includes('I deleted only these saves'), 'Upload only changed: off again = the normal upload');
  }
  { // 2026-12-04 (a user's idea): the Upload page lists every prepared save and offers to change another one too
    const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : '';
    const ps = h.root.querySelector('.prepared-saves');
    check(ps && ps.querySelectorAll('li').length >= 1 && /go(es)? up/.test(dp(ps)),'Upload page lists the prepared saves');
    check(ps.querySelector('[data-action="editAgain"]') && /Change another save too/.test(dp(ps)),'Upload page offers Change another save too');
    // 0.6.4, the owner: "many texts and not very clear here?". The swap is said inside the save's own card, in one short
    // line; the in-game line names the save swapped in (its name and %, as the game shows it), never the old save's name
    { const li = ps.querySelectorAll('li').find(x=>x.querySelector('.swap-upload')), sw = h.sandbox.SaveDemo.create('upload').state.slots.find(x=>x.modified && x.swappedFrom);
      const gw = li && li.querySelector('.game-where'), txt = gw ? dp(gw) : '';
      check(li && sw && /Replaced by/.test(dp(li.querySelector('.swap-upload'))) && dp(li.querySelector('.swap-upload')).includes(sw.swappedFrom.subtitle) && dp(li.querySelector('.swap-upload')).includes(sw.swappedFrom.user),
        'Upload page: the swapped save\'s card says what replaces it and from whom');
      check(gw && txt.includes(`“${sw.swappedFrom.subtitle}”`) && txt.includes(String(sw.swappedFrom.progress)) && !txt.includes(`“${sw.subtitle}”`) && !txt.includes(String(sw.progress) + '%'),
        'Upload page: "In the game" names the save swapped in (its name and %), not the old one', txt);
      check(!/This upload replaces|Want to change another save|no new pairing\./.test(dp(h.root.querySelector('.manifest') || h.root)) && !h.root.querySelector('.manifest > .swap-upload'),
        'Upload page: no long swap or "change another save" sentences any more'); }
    // 0.6.2 (owner: "how can I know which car is added"): cars the engine left out because the save already had them, by name
    { const cs = ps.querySelector('.cars-skipped'), txt = cs ? dp(cs) : '';   // the page is in Chinese here (language switch above)
      check(cs && /Banshee, Schafter V12/.test(txt) && !/\{names\}/.test(txt) && txt.length > 'Banshee, Schafter V12'.length + 4,'Upload page names the cars left out because the save already has them'); }
    h.click('.prepared-saves [data-action="editAgain"]');
    check(/Pick another save to change it too/.test(dp(h.root)),'Change another save too goes back to edit and says every prepared save goes up together');
    check(!h.root.querySelector('.prepared-saves') && h.root.querySelector('[data-action="toUpload"]'),'Back on the edit page, with Go to upload');
    h.click('[data-dd="save"]'); check(/Prepared/.test(dp(h.root.querySelector('.dd-menu'))),'The save list marks a prepared save'); h.click('[data-dd="save"]');
    h.click('[data-action="toUpload"]'); check(h.root.querySelector('.prepared-saves'),'Go to upload shows the prepared saves again');
  }
  { // 0.7.0 (the owner: "just hide the autosave ... so people don't get confused"; before: "always warn them about the autosave")
    const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : '';
    h.language('en'); h.scenario('edit');
    check(!h.root.querySelector('.autosave-warn'),'Autosave: a normal save is picked first, no warning');
    h.click('[data-dd="save"]');
    const opts = h.root.querySelectorAll('.dd-option');
    check(opts.length >= 2 && !opts.some(x=>x.dataset.value === 'sdimg_sce_sdmemory') && opts.every(x=>!/Autosave/.test(dp(x))),'Autosave: hidden from the save list while the account has a normal save', opts.map(x=>x.dataset.value).join());
    h.click('[data-dd="save"]');
    h.language('zh');
  }
  { // 0.8.9 (owner): "a favorite star for the saves of the ps5 ... they have to show in the favorite down as favorites".
    // A star on each row of "Choose a save"; one star with Save Swap's ★ Favorites and the ☆ Favorite button. Undone at the end.
    const q = s => h.root.querySelector(s), qa = s => h.root.querySelectorAll(s), langs = Object.keys(h.sandbox.UI_LANGUAGES), EN = h.sandbox.UI_COPY.en;
    h.language('en'); h.scenario('edit'); h.click('[data-action="swapLoad"]');
    const chosen = () => q('[data-action="ddToggle"][data-dd="save"]').dataset.value, star = f => qa('.dd-star').find(b=>b.dataset.value === f), fav3 = () => !!q('[data-src="demo-swap-3"]')?.attrs['data-fav'];
    const favBtn = () => /\bon\b/.test(q('.save-fav')?.attrs.class || ''), before = chosen(), S1 = 'sdimg_SAVEDATASARC0001', S2 = 'sdimg_SAVEDATASARC0002';
    h.click('[data-dd="save"]');
    const rows = qa('.dd-menu li');
    check(rows.length >= 2 && rows.every(li=>li.querySelector('.dd-option') && li.querySelector('.dd-star') && li.querySelector('.dd-star').attrs['aria-pressed'] === 'false' && li.querySelector('.dd-star').textContent === '☆'
      && /^Add to favorites: /.test(li.querySelector('.dd-star').attrs['aria-label'] || '') && li.querySelector('.dd-star').attrs.title === li.querySelector('.dd-star').attrs['aria-label']),'Choose a save: every row has an empty star with a title and label', rows.length);
    check(!q('.dd-option .dd-star'),'Choose a save: the star is not inside the row\'s button');
    const other = [S1, S2].find(f=>f !== before) || S2;
    h.click(`.dd-star[data-value="${other}"]`);
    check(q('.dd-menu') && chosen() === before && star(other).attrs['aria-pressed'] === 'true' && star(other).textContent === '★' && /\bon\b/.test(star(other).attrs.class)
      && /^Remove from favorites: /.test(star(other).attrs['aria-label']),'Choose a save: a click stars the row, the list stays open and the chosen save does not change');
    check(q('.dd-menu .dd-option').dataset.value === other,'Choose a save: the starred save moves to the top');
    h.click(`.dd-star[data-value="${other}"]`);
    check(q('.dd-menu') && chosen() === before && star(other).attrs['aria-pressed'] === 'false','Choose a save: a second click takes the star off');
    h.click(`.dd-star[data-value="${S1}"]`);
    check(star(S1).attrs['aria-pressed'] === 'true' && q('.dd-menu'),'Choose a save: Manual save 1 starred');
    h.click('[data-dd="save"]');
    check(q('[data-action="swapTab"][data-tab="fav"]') && fav3(),'starred in the dropdown: its Save Swap copy (same PS5 user, same file) is a favorite, and ★ Favorites appears');
    h.click('[data-action="swapTab"][data-tab="fav"]');
    check(qa('[data-swap]').length === 1 && q('[data-swap="demo-swap-3"]'),'★ Favorites holds the save starred in the dropdown');
    check(chosen() === S1 && favBtn() && q('.save-fav').attrs['aria-pressed'] === 'true','the ☆ Favorite button under the account box shows the same star');
    h.click('[data-action="swapFav"][data-id="demo-swap-3"]');
    check(!q('[data-action="swapTab"][data-tab="fav"]') && !fav3(),'unstarred in Save Swap: gone from Favorites');
    h.click('[data-dd="save"]');
    check(star(S1).attrs['aria-pressed'] === 'false' && star(S1).textContent === '☆','unstarred in Save Swap: the dropdown row star is off too');
    h.click('[data-dd="save"]');
    h.click('[data-action="swapFav"][data-id="demo-swap-3"]');
    h.click('[data-dd="save"]');
    check(star(S1).attrs['aria-pressed'] === 'true' && fav3(),'starred in Save Swap: the dropdown row shows the star');
    h.click(`.dd-star[data-value="${S1}"]`); h.click('[data-dd="save"]');
    check(!q('[data-action="swapTab"][data-tab="fav"]') && !fav3() && !favBtn(),'unstarred in the dropdown: gone from Favorites and from the ☆ Favorite button');
    h.click('[data-action="saveFav"]');
    check(favBtn() && fav3() && q('[data-action="swapTab"][data-tab="fav"]'),'☆ Favorite button: the save shows under ★ Favorites');
    h.click('[data-dd="save"]'); h.click(`.dd-star[data-value="${S1}"]`); h.click('[data-dd="save"]');
    check(!favBtn() && !fav3() && !q('[data-action="swapTab"][data-tab="fav"]'),'removed in the dropdown: off on the button and in Save Swap');
    const stored = JSON.parse(h.sandbox.localStorage.getItem('axo.saveLabels') || '{}');
    check(!Object.values(stored).some(v=>v.fav),'all stars are off again at the end');
    for (const lang of langs) {
      const C = h.sandbox.UI_COPY[lang];
      check(['favAdd','favRemove','favAdded','favRemoved'].every(k=>typeof C[k] === 'string' && C[k].trim() && (lang === 'en' || C[k] !== EN[k])),`${lang}: the dropdown star has its texts`);
    }
    h.language('zh'); h.click('[data-dd="save"]');
    check(qa('.dd-star').length >= 2 && qa('.dd-star').every(b=>b.attrs['aria-label'].startsWith(h.sandbox.UI_COPY.zh.favAdd + ': ')),'zh: the dropdown star speaks Chinese (2026-12-11 review: on 2 or more rows)');
    h.click('[data-dd="save"]');
  }
  { // 0.8.9: the ★ of a PS5 save follows it into the next download from the PS5, and Clean up keeps it (own page: more demo data)
    const g = createHarness(), q = s => g.root.querySelector(s), fav = id => !!q(`[data-src="${id}"]`)?.attrs['data-fav'];
    g.language('en'); g.scenario('edit'); g.click('[data-action="swapLoad"]');
    g.click('[data-dd="save"]'); g.click('.dd-star[data-value="sdimg_SAVEDATASARC0001"]'); g.click('[data-dd="save"]');
    check(fav('demo-swap-3'),'next download: before it, the starred save\'s copy is a favorite');
    g.sandbox.SaveDemo.addSwapSource({id:'demo-swap-5',title:'PPSA01547',region:'NA / EU',user:'Player',subtitle:'Fresh Start',file:'SARC0001',where:'20261129-090000',saved:1795410000,progress:5,gameSaved:1795409500});
    g.scenario('edit'); g.click('[data-action="swapLoad"]');
    g.click('[data-action="swapTab"][data-tab="fav"]');
    check(fav('demo-swap-5') && !fav('demo-swap-3') && q('[data-swap="demo-swap-5"]') && !q('[data-swap="demo-swap-3"]'),'next download: ★ Favorites shows the newest copy of the starred save');
    g.click('[data-dd="save"]');
    check(q('.dd-star[data-value="sdimg_SAVEDATASARC0001"]').attrs['aria-pressed'] === 'true','next download: the dropdown row keeps its star'); g.click('[data-dd="save"]');
    g.advance(10 * 86400 * 1000);
    if (!q('[data-action="swapUser"][data-user="Player"]')) g.click('[data-action="swapShowAll"]');
    g.click('[data-action="swapUser"][data-user="Player"]');
    g.click('[data-action="swapClean"]'); g.click('[data-action="swapClean"]');
    g.click('[data-action="swapTab"][data-tab="del"]');
    check(q('[data-action="swapRestore"][data-id="demo-swap-3"]') && !q('[data-action="swapRestore"][data-id="demo-swap-5"]'),'Clean up: the old copy goes to Deleted, the starred newest copy stays');
    g.click('[data-action="swapTab"][data-tab="fav"]');
    check(fav('demo-swap-5') && q('[data-swap="demo-swap-5"]'),'Clean up: the starred save is still under ★ Favorites');
  }
  { // 0.8.9 review: an older copy starred by hand in Save Swap keeps its star when the save is starred and unstarred in the dropdown
    const g = createHarness(), q = s => g.root.querySelector(s), fav = id => !!q(`[data-src="${id}"]`)?.attrs['data-fav'], S1 = 'sdimg_SAVEDATASARC0001';
    const ddStar = () => { g.click('[data-dd="save"]'); const on = q(`.dd-star[data-value="${S1}"]`).attrs['aria-pressed'] === 'true'; g.click('[data-dd="save"]'); return on; };
    g.sandbox.SaveDemo.addSwapSource({id:'demo-swap-5',title:'PPSA01547',region:'NA / EU',user:'Player',subtitle:'Fresh Start',file:'SARC0001',where:'20261129-090000',saved:1795410000,progress:5,gameSaved:1795409500});
    g.language('en'); g.scenario('edit'); g.click('[data-action="swapLoad"]');
    if (!q('[data-action="swapOlder"]') && !q('[data-action="swapFav"][data-id="demo-swap-3"]')) g.click('[data-action="swapShowAll"]');
    if (!q('[data-action="swapFav"][data-id="demo-swap-3"]')) g.click('[data-action="swapOlder"]');
    g.click('[data-action="swapFav"][data-id="demo-swap-3"]');
    check(fav('demo-swap-3') && !fav('demo-swap-5') && !ddStar(),'older copy starred by hand: only that copy is a favorite; the dropdown star (the newest copy) stays off');
    g.click('[data-dd="save"]'); g.click(`.dd-star[data-value="${S1}"]`); g.click('[data-dd="save"]');
    check(ddStar() && fav('demo-swap-5') && fav('demo-swap-3'),'dropdown star on: the newest copy is a favorite too, the hand-starred older copy still is');
    g.click('[data-dd="save"]'); g.click(`.dd-star[data-value="${S1}"]`); g.click('[data-dd="save"]');
    check(!ddStar() && !fav('demo-swap-5') && fav('demo-swap-3'),'dropdown star off: the newest copy loses it, the older copy starred by hand keeps its star');
    // 2026-12-11 review (test-honesty-2): the other way round: with the save starred in the dropdown, unstarring the older
    // copy starred by hand (in Save Swap) takes only that copy's star; the PS5 save and its newest copy keep theirs
    const fav3 = () => { if (!q('[data-action="swapFav"][data-id="demo-swap-3"]')) g.click('[data-action="swapOlder"]'); g.click('[data-action="swapFav"][data-id="demo-swap-3"]'); };
    g.click('[data-dd="save"]'); g.click(`.dd-star[data-value="${S1}"]`); g.click('[data-dd="save"]');
    fav3();
    check(ddStar() && fav('demo-swap-5') && !fav('demo-swap-3'),'unstarring the hand-starred older copy in Save Swap: only that copy loses its star; the dropdown star and the newest copy keep theirs');
    g.click('[data-dd="save"]'); g.click(`.dd-star[data-value="${S1}"]`); g.click('[data-dd="save"]'); fav3();   // back as before, for Clean up below
    check(!ddStar() && !fav('demo-swap-5') && fav('demo-swap-3'),'and back: dropdown star off, the older copy starred by hand again');
    g.advance(10 * 86400 * 1000);
    if (!q('[data-action="swapUser"][data-user="Player"]')) g.click('[data-action="swapShowAll"]');
    g.click('[data-action="swapUser"][data-user="Player"]');
    g.click('[data-action="swapClean"]'); g.click('[data-action="swapClean"]');
    g.click('[data-action="swapTab"][data-tab="del"]');
    check(q('[data-action="swapRestore"][data-id="demo-swap-5"]') && !q('[data-action="swapRestore"][data-id="demo-swap-3"]'),'Clean up: the hand-starred older copy stays out of Deleted');
    g.click('[data-action="swapTab"][data-tab="fav"]');
    check(q('[data-swap="demo-swap-3"]') && fav('demo-swap-3'),'Clean up: the hand-starred older copy is still under ★ Favorites');
  }
  { // 2026-12-11 review (page-logic-7): a star set in Save Swap on the newest copy of another PS5 user's save shows in that
    // user's "Choose a save" at once, without opening Save Swap first; unstarring it there takes it off again
    const storage = new Map(), g = createHarness(true, storage), q = s => g.root.querySelector(s), S2 = 'sdimg_SAVEDATASARC0002', tick = () => new Promise(r=>setImmediate(r));
    g.language('en'); g.scenario('edit'); g.click('[data-action="swapLoad"]');
    g.click('[data-action="swapShowAll"]'); g.click('[data-action="swapHidden"]'); g.click('[data-action="swapMine"][data-user="Friend_99"]');   // the user's second PS5 account
    if (!q('[data-action="swapUser"][data-user="Friend_99"]')) g.click('[data-action="swapShowAll"]');
    g.click('[data-action="swapUser"][data-user="Friend_99"]');
    g.click('[data-action="swapFav"][data-id="demo-swap-2"]'); await tick(); await tick();
    const friend = async () => { const sent = [], r = createHarness(false, storage); await tick();
      const st = JSON.parse(JSON.stringify(g.sandbox.SaveDemo.create('edit').state)); st.user = {...st.user, id:'review-friend', name:'Friend_99'};
      r.sandbox.fetch = async(url, options = {}) => { if (options.method === 'POST') { sent.push(url); return {ok:true,json:async()=>({})}; } return {ok:true,json:async()=>JSON.parse(JSON.stringify(st))}; };
      await r.timeouts.pop().fn(); await tick();
      r.click('[data-dd="save"]'); const on = r.root.querySelector(`.dd-star[data-value="${S2}"]`)?.attrs['aria-pressed'], other = r.root.querySelector('.dd-star[data-value="sdimg_SAVEDATASARC0001"]')?.attrs['aria-pressed'];
      r.click('[data-dd="save"]'); return {on, other, sent}; };
    const a = await friend();
    check(a.on === 'true' && a.other === 'false' && !a.sent.includes('/api/swap_sources'),'Friend_99\'s newest copy starred in Save Swap: his "Choose a save" shows that save starred at once (no Save Swap list asked), and only that one', a);
    g.click('[data-action="swapFav"][data-id="demo-swap-2"]'); await tick(); await tick();
    const b = await friend();
    check(b.on === 'false','unstarred in Save Swap: his "Choose a save" star is off again', b); }
  { // 2026-12-04 (owner): Save Swap "Pick several": tick up to 3 saves, choose where each goes, one button swaps them all
    h.scenario('edit'); h.click('[data-action="swapLoad"]');
    check(h.root.querySelector('[data-action="swapMulti"]'),'Save Swap offers Pick several saves');
    h.click('[data-action="swapMulti"]');
    if (!h.root.querySelector('[data-action="swapUser"][data-user="Friend_99"]')) h.click('[data-action="swapShowAll"]');
    h.click('[data-action="swapUser"][data-user="Friend_99"]');
    const boxes = h.root.querySelectorAll('[data-swapm]');
    check(boxes.length >= 2 && !h.root.querySelector('[data-swap]'),'Pick several: checkboxes instead of one radio');
    for (const k of [0, 1]) { const b = h.root.querySelectorAll('[data-swapm]')[k]; b.checked = true; h.dispatch('change',b); }
    const sel = h.root.querySelectorAll('[data-swapinto]'), first = sel.map(e=>e.value);
    check(h.root.querySelectorAll('.swap-many-row').length === 2 && sel.length === 2 && first[0] !== first[1],'two picks go into two different saves by default');
    const go = h.root.querySelector('[data-action="swapMany"]');
    check(go && !go.disabled,'Swap 2 saves button ready');
    const s2 = h.root.querySelectorAll('[data-swapinto]')[1]; s2.value = h.root.querySelectorAll('[data-swapinto]')[0].value; h.dispatch('change',s2);
    check(h.root.querySelector('[data-action="swapMany"]').disabled && h.root.querySelector('.swap-card .inline-error'),'two picks into the same save: blocked with a note');
    const s3 = h.root.querySelectorAll('[data-swapinto]')[1]; s3.value = first[1]; h.dispatch('change',s3);
    h.click('[data-action="swapMany"]'); check(h.doc.getElementById('scenario').value === 'patching','Swap several is simulated in demo');
    h.scenario('upload');                // the checks below go on from the Upload page
  }
  let checkbox = h.doc.getElementById('deleted'); checkbox.checked = true; h.dispatch('change',checkbox);
  check(!h.root.querySelector('[data-action="upload"]').disabled,'Deletion confirmation enables upload');
  h.click('[data-action="upload"]'); check(h.doc.getElementById('scenario').value === 'preparing','Mock upload is simulated');
  h.scenario('subnet_upload'); checkbox = h.doc.getElementById('deleted'); checkbox.checked = true; h.dispatch('change',checkbox);
  check(h.root.querySelector('[data-action="upload"]').disabled,'Subnet mismatch blocks upload after deletion confirmation');
  h.root.querySelector('[data-action="upload"]').disabled = false; h.click('[data-action="upload"]');
  check(h.doc.getElementById('scenario').value === 'subnet_upload','Upload action guard cannot be bypassed by enabling the button');
  h.scenario('subnet_retry'); check(h.root.querySelector('[data-action="recover"]').disabled,'Subnet mismatch disables upload retry');
  h.root.querySelector('[data-action="recover"]').disabled = false; h.click('[data-action="recover"]');
  check(h.doc.getElementById('scenario').value === 'subnet_retry','Retry guard cannot start upload on mismatched subnet');
  h.scenario('subnet_unknown'); checkbox = h.doc.getElementById('deleted'); checkbox.checked = true; h.dispatch('change',checkbox);
  check(!h.root.querySelector('[data-action="upload"]').disabled,'Unknown subnet permits upload after confirmation');
  h.scenario('subnet_download'); check(!h.root.querySelector('[data-action="download"]').disabled,'Subnet mismatch does not block download');
  h.click('[data-action="download"]'); check(h.doc.getElementById('scenario').value === 'connecting','Download action permitted on different networks');
  check(h.doc.getElementById('subnet-warning'),'Simulated download retains the console subnet status');
  h.scenario('subnet_connect'); check(!h.root.querySelector('[data-action="pair"]').disabled,'Subnet mismatch does not block pairing');
  h.scenario('need_power');
  check(h.doc.activeElement.id === 'power-dialog','Power dialog container receives initial focus');
  check(h.doc.getElementById('power-title').getAttribute('tabindex') === null,'Power title is not a focus target');
  const dialog = h.doc.getElementById('power-dialog');
  check(dialog.getAttribute('aria-modal') === 'true' && dialog.getAttribute('aria-labelledby') === 'power-title','Power dialog retains accessible name and modality');
  const focusable = h.root.querySelectorAll('.power-layout button:not(:disabled), .power-layout select, .power-demo button:not(:disabled), .power-demo select');
  h.dispatch('keydown',dialog,{key:'Tab',shiftKey:true});
  check(h.doc.activeElement === focusable.at(-1),'Shift-Tab from dialog wraps to last control');
  h.dispatch('keydown',h.doc.activeElement,{key:'Tab',shiftKey:false});
  check(h.doc.activeElement === focusable[0],'Tab from last control wraps to first');
  h.scenario('need_power'); h.advance(61000); check(h.doc.getElementById('countdown').textContent === '03:59','Power countdown');
  h.advance(300000); check(h.doc.getElementById('countdown').textContent === '00:00','Countdown never negative');
  h.click('[data-action="next"]'); check(h.doc.getElementById('scenario').value !== 'need_power','Can exit power scene through panel');
  h.scenario('hint'); check(h.root.innerHTML.includes(h.sandbox.UI_COPY.zh.consoleHasSaveDesc),'Old-save hint rendered');
  h.scenario('garlic_wait'); check(h.root.innerHTML.includes(h.sandbox.UI_COPY.zh.garlicWaitDesc),'GarlicSaves wait banner rendered');
  { const w0 = h.doc.getElementById('garlic-wait').textContent; h.advance(10000); const w1 = h.doc.getElementById('garlic-wait').textContent;
    check(/^\d+:\d\d$/.test(w0) && /^\d+:\d\d$/.test(w1) && w1 < w0,`GarlicSaves wait counts down (${w0} -> ${w1})`); }
  h.scenario('uploaded'); h.click('[data-action="restore"]'); check(h.doc.getElementById('scenario').value === 'restore','Restore leads to upload checklist');
  h.scenario('uploaded'); h.click('[data-action="download"]'); check(h.doc.getElementById('scenario').value === 'connecting','Edit again starts download');
  h.scenario('empty'); h.doc.getElementById('ip').value = '999.0.0.1'; h.dispatch('submit',h.doc.getElementById('ip-form'));
  check(h.doc.getElementById('ip-error').textContent.length > 0,'Invalid IP rejected');
  h.doc.getElementById('ip').value = '192.168.1.20'; h.dispatch('submit',h.doc.getElementById('ip-form'));
  check(h.doc.getElementById('scenario').value === 'pair','Manual connect is simulated');
  // Source-derived coverage prevents accidentally omitting a documented code or stage.
  const api = fs.readFileSync(path.join(here,'../docs/API.md'),'utf8');
  const stageSection = api.split('## job.stage')[1].split('## job.error.code')[0];
  for (const [,id] of stageSection.matchAll(/`([a-z_]+)`/g)) if (!['progress','files','total'].includes(id)) check(scenarios.some(s=>s.id === id),`Documented stage ${id}`);
  const errorSection = api.split('## job.error.code')[1];
  for (const [,id] of errorSection.matchAll(/`([a-z_]+)`/g)) check(h.sandbox.SaveDemo.errors.includes(id),`Documented error ${id}`);
  for (const id of ['busy','no_console','no_session','nothing_to_upload']) check(h.sandbox.SaveDemo.errors.includes(id),`HTTP 409 ${id}`);
  // Exercise every mock task action and retry, then flush promises to catch attempted requests.
  for (const scene of scenarios) {
    h.scenario(scene.id);
    const recovery = h.root.querySelector('[data-action="recover"]');
    if (recovery) h.dispatch('click',recovery);
  }
  for (const [scene,action] of [['connect','discover'],['pair','pair'],['download','download'],['connecting','cancel'],['network','network']]) {
    h.scenario(scene); h.click(`[data-action="${action}"]`);
  }
  await new Promise(resolve=>setImmediate(resolve));
  check(h.fetches.length === 0,'All demo interactions and retries make zero requests');
  const real = createHarness(false);
  await new Promise(resolve=>setImmediate(resolve));
  check(real.fetches.length === 1 && real.fetches[0].url === '/api/state','Normal startup only GETs state');
  check(!real.root.querySelector('#scenario'),'No demo controls in normal mode');
  check(real.timeouts.some(t=>t.ms === 1000),'State polling scheduled after one second');
  // Use an in-memory server to verify the real transport adapter. This fetch
  // replacement has no route to a network socket, including for POST tests.
  const memoryRequests = [];
  let serverState = real.sandbox.SaveDemo.create('edit').state;
  real.sandbox.fetch = async(url,options = {})=>{
    memoryRequests.push({url,options});
    if (options.method === 'POST') {
      if (url === '/api/patch') serverState = real.sandbox.SaveDemo.create('patching').state;
      return {ok:true,json:async()=>({job:serverState.job.id})};   // as the engine answers a job POST: {"job": <id>}; the page re-reads the state
    }
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(serverState))};
  };
  { const typed = real.root.querySelector('[data-money="inv:0:329"]'); typed.value = '25,000,000'; real.dispatch('input',typed); }
  real.doc.getElementById('advanced').open = true;
  serverState.job.log.push({t:1795400000,m:'Progress changed'});
  await real.timeouts.pop().fn();
  check(real.root.querySelector('[data-money]').value === '25,000,000','Polling preserves edited amounts');
  check(real.doc.getElementById('advanced').open,'Polling preserves expanded details');
  real.click('[data-action="patch"]');
  await new Promise(resolve=>setImmediate(resolve));
  const patch = memoryRequests.find(r=>r.options.method === 'POST');
  check(patch.url === '/api/patch','Patch adapter selects documented endpoint (memory only)');
  const payload = JSON.parse(patch.options.body);
  check(payload.slot === 'sdimg_SAVEDATASARC0001','Patch targets selected latest slot');
  check(payload.changes.length === 1,'Patch only includes the balance typed by hand');
  check(payload.changes[0].value === 5000 && payload.changes[0].newValue === 25000000,'Patch retains original value and sends newValue');
  check(payload.changes.every(c=>Object.keys(c).sort().join(',') === 'idx,inv,newValue,value'),'Patch payload has exactly the documented fields');
  check(real.root.querySelector('.running'),'Returned job immediately renders running state');
  // Poll subnet changes as independent response objects, just like JSON over HTTP.
  serverState = real.sandbox.SaveDemo.create('upload').state;
  await real.timeouts.pop().fn();
  checkbox = real.doc.getElementById('deleted'); checkbox.checked = true; real.dispatch('change',checkbox);
  for (const sameSubnet of [false,true,null,undefined,false]) {
    serverState.console.sameSubnet = sameSubnet;
    await real.timeouts.pop().fn();
    check(!!real.doc.getElementById('subnet-warning') === (sameSubnet === false),`Polling sameSubnet=${sameSubnet}: warning`);
    check(real.root.querySelector('[data-action="upload"]').disabled === (sameSubnet === false),`Polling sameSubnet=${sameSubnet}: button state`);
  }
  const requestCount = memoryRequests.length;
  real.root.querySelector('[data-action="upload"]').disabled = false;
  real.click('[data-action="upload"]');
  await new Promise(resolve=>setImmediate(resolve));
  check(memoryRequests.length === requestCount,'Mismatched subnet is rejected before real transport adapter');
  serverState = real.sandbox.SaveDemo.create('need_power').state;
  await real.timeouts.pop().fn();
  check(real.doc.activeElement.id === 'power-dialog','Polling opens power dialog with container focus');
  const cancel = real.doc.getElementById('power-dialog').querySelector('[data-action="cancel"]');
  cancel.focus(); real.dispatch('keydown',cancel,{key:'Tab'});
  check(real.root.querySelector('.power-layout select'),'Normal power dialog offers language control');
  cancel.focus();
  serverState = real.sandbox.SaveDemo.create('downloading').state;
  await real.timeouts.pop().fn();
  check(real.doc.activeElement.id === 'screen-title','Focus returns to current step after power dialog closes');
  real.sandbox.fetch = async()=>{throw new Error('Simulated disconnection');};
  await real.timeouts.pop().fn();
  check(!real.root.innerHTML.includes(real.sandbox.UI_COPY.en.offline),'One failed poll does not report stopped');
  await real.timeouts.pop().fn(); await real.timeouts.pop().fn();
  check(real.root.innerHTML.includes(real.sandbox.UI_COPY.en.offline),'Offline status is visible');
  check(!real.root.querySelector('[data-action="cancel"]') && !real.root.querySelector('.running'),'Offline removes task controls and spinners');
  serverState = real.sandbox.SaveDemo.create('edit').state;
  serverState.slots[0].subtitle = '<img src=x onerror=alert(1)>';
  real.sandbox.fetch = async()=>({ok:true,json:async()=>serverState});
  await real.timeouts.pop().fn();
  check(!real.root.innerHTML.includes(real.sandbox.UI_COPY.en.offline),'Polling recovers from disconnection');
  check(!real.root.querySelector('img') && real.root.innerHTML.includes('&lt;img'),'API text is escaped');
  await roundThreeChecks();
  await premiumChecks();
  await savesChecks();
  await ownerChecks();
  await keyChecks();
  await engine032Checks();
  await reviewChecks();
  await garlicChecks();
  await catalogChecks();
  await doctorChecks();
  await communityChecks();
  await safeSwapChecks();
  await friendsChecks();
  console.log('PASS: Share with Friends (own card under Community saves in 10 languages, three options, Your codes and Take back, a send with the two people and the flying save, the code as tiles, Receive: XXXX-XXXX, the save it replaces, Import to PS5 and its steps; no request in the demo; real transport and the job: steps, a wrong code on this page, then the Upload screen with whose save it is).');
  await memberChecks();
  await twinChecks();
  await hideIpChecks();
  await explorePackChecks();
  await completionChecks();
  await inspectChecks();
  await outfitStudioChecks();
  await stage3dStudioChecks();
  await carFamilyChecks();
  await trophyChecks();
  await playAsChecks();
  await shareCodesChecks();
  console.log('PASS: 0.6.4 one PSN account with saves of both GTA VI versions: Choose a console user lists it once (with its 2 versions); the account list, the account menu and the bar name each version; the other version can be opened.');
  console.log('PASS: 0.6.3 Join our Discord welcome (once, after What’s new, Join / Maybe later, 10 languages), new members (owner copy: bell, popup, 7 days, Seen), account bar on top + sidebar card under the steps.');
  console.log(`PASS: ${scenarios.length} scenarios × 10 languages; ${assertions} assertions.`);
  console.log('PASS: HTML structure, JavaScript parsing, mock isolation, controls, validation, countdown, and normal GET-only startup.');
  console.log('NOT CHECKED: browser layout and real-console operations. No network requests were made.');
}
// 0.6.4 (the owner, 2026-12-06): "why am I getting double account like that on same user". One PSN account with saves of
// both GTA VI versions (NA / EU PPSA01547, AU / NZ PPSA38500) is one entry per version. Choose a console user (the PS5 sends
// every save of the account chosen) lists the account once with its versions (engine ask_account: regions); after the
// download each entry names its version, only the open entry is "Open now", and the other version can be opened.
// 0.8.6 Hide IP (a Discord user: "also add a hide ip"): the switch beside the language menu masks every IPv4 address in the
// page's text (home ranges keep their first two parts), keeps attributes as they are, is remembered on this PC and turns off again.
async function hideIpChecks() {
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const storage = new Map();
  const h = createHarness(true, storage);
  h.language('en'); h.scenario('connect');
  const btn = () => h.root.querySelector('[data-action="ipToggle"]');
  check(btn() && deep(btn()).includes('Hide IP') && btn().attrs['aria-pressed'] === 'false', 'Hide IP: the switch is beside the language menu, off at first', btn() && deep(btn()));
  check(/192\.168\.1\.20\b/.test(deep(h.root)), 'Hide IP: off, the PS5 address shows in full');
  h.click('[data-action="ipToggle"]');
  const text = deep(h.root);
  check(!/192\.168\.1\.20\b/.test(text) && text.includes('192.168.x.x'), 'Hide IP: on, the PS5 address shows as 192.168.x.x', text.match(/192\.168\.[\dx.]+/g));
  check(!/\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/.test(text), 'Hide IP: on, no full IPv4 address is left anywhere in the page text');
  check(storage.get('axo.hideIp') === '1' && btn().attrs['aria-pressed'] === 'true' && deep(btn()).includes('Show IP'), 'Hide IP: remembered on this PC; the switch now says Show IP');
  const again = createHarness(true, storage); again.language('en'); again.scenario('connect');
  check(!/192\.168\.1\.20\b/.test(deep(again.root)), 'Hide IP: a new page opens with the addresses still hidden');
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    const c = h.sandbox.UI_COPY[lang];
    check(['ipHide','ipShow','ipTitle','ipHidden','ipShown'].every(k => typeof c[k] === 'string' && c[k].length > 0), `${lang}: Hide IP texts translated`);
  }
  h.click('[data-action="ipToggle"]');
  check(/192\.168\.1\.20\b/.test(deep(h.root)) && storage.get('axo.hideIp') === '0', 'Hide IP: off again, the address shows in full');
}
async function twinChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const h = createHarness();
  const realPage = async(server, sent) => {
    const r = createHarness(false); await flush();
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') sent.push({url, body:JSON.parse(options.body || '{}')});
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    r.poll = async() => { const i = r.timeouts.findLastIndex(t=>t.ms === 1000); if (i >= 0) await r.timeouts.splice(i,1)[0].fn(); await flush(); await flush(); };
    await r.poll(); r.language('en'); await flush();
    return r;
  };
  const accounts = [{entryId:1,owner:'demo',name:'Player',title:'PPSA01547',region:'NA / EU',saved:1795643199,downloaded:true},
    {entryId:3,owner:'demo',name:'Player',title:'PPSA38500',region:'AU / NZ',saved:1795640000,downloaded:true},
    {entryId:2,owner:'friend',name:'Friend_99',title:'PPSA01547',region:'NA / EU',saved:1795409000,downloaded:false},
    {entryId:null,owner:'newbie',name:'NewUser',title:null,region:null,saved:0,downloaded:false,noSave:true,new:true}];
  // 1. the edit page: the account menu shows the open entry (NA / EU) and names both versions; Friend_99 has one, no label
  { const sent = [], server = {...h.sandbox.SaveDemo.create('edit').state,news:{phone:true,discord:true},whatsNew:null,user:{id:'demo',name:'Player'},entryId:1,accounts};
    const r = await realPage(server, sent), q = s => r.root.querySelector(s);
    const dd = q('#dd-account');
    check(dd && dd.attrs['data-value'] === '1' && deep(dd).includes('NA / EU · GTA VI saved'), 'Twin: the account menu shows the open entry with its version (NA / EU)', dd && deep(dd));
    const bar = q('.acct-bar');
    check(bar && deep(bar).includes('Player') && deep(bar).includes('NA / EU · GTA VI saved'), 'Twin: the bar on top names the open version', bar && deep(bar));
    r.click('#dd-account'); await flush();
    const opts = r.root.querySelectorAll('.dd-option');
    check(opts.length === 4 && deep(opts[0]).includes('NA / EU · GTA VI saved') && deep(opts[1]).includes('AU / NZ · GTA VI saved')
      && !deep(opts[2]).includes('NA / EU') && deep(opts[2]).includes('click to download') && opts[3].attrs.disabled !== undefined,
      'Twin: the menu: Player NA / EU, Player AU / NZ, Friend_99 (one version: no label), NewUser (no save)', opts.map(o=>deep(o).replace(/\s+/g,' ').trim()));
    check(r.root.querySelectorAll('.dd-check').length === 1, 'Twin: one tick in the menu (the open entry), not two');
    r.click('#dd-account-1'); await flush(); await flush();
    check(sent.some(x=>x.url === '/api/account' && x.body.entryId === 3), 'Twin: picking Player AU / NZ opens that entry (/api/account entryId 3)', sent);
  }
  // 2. the account list: only the open entry is "Open now"; the other version can be opened and has no Remove (it is the open account)
  { const sent = [], server = {...h.sandbox.SaveDemo.create('edit').state,news:{phone:true,discord:true},whatsNew:null,user:{id:'demo',name:'Player'},entryId:1,accounts};
    const r = await realPage(server, sent);
    r.click('#switch-account-top'); await flush();
    const rows = r.root.querySelectorAll('.acct'), main = row => row.children.find(c=>(c.attrs.class || '').includes('acct-main'));
    const open = rows.filter(x=>deep(x).includes('Open now'));
    const twin = rows.find(x=>main(x)?.attrs['data-entry'] === '3'), friend = rows.find(x=>main(x)?.attrs['data-entry'] === '2');
    check(rows.length === 4 && open.length === 1 && main(open[0]).attrs['data-entry'] === '1' && deep(open[0]).includes('NA / EU · GTA VI saved'),
      'Twin: the account list: one "Open now" (Player NA / EU)', rows.map(x=>deep(x).replace(/\s+/g,' ').trim()));
    check(twin && main(twin).attrs.disabled === undefined && deep(twin).includes('AU / NZ · GTA VI saved') && deep(twin).includes('Open →') && !twin.querySelector('.acct-x'),
      'Twin: Player AU / NZ can be opened, and has no Remove (that would drop the open account)', twin && deep(twin));
    check(friend && friend.querySelector('.acct-x') && !deep(friend).includes('NA / EU'), 'Twin: Friend_99 (one version): no version label, Remove as before');
    const n0 = sent.length;
    if (open[0]) { r.dispatch('click', main(open[0])); await flush(); await flush(); }
    check(!sent.slice(n0).some(x=>x.url === '/api/account'), 'Twin: the open entry sends nothing', sent.slice(n0));
    if (twin) { r.dispatch('click', main(twin)); await flush(); await flush(); }
    check(sent.slice(n0).some(x=>x.url === '/api/account' && x.body.entryId === 3), 'Twin: Open → on Player AU / NZ opens that entry (/api/account entryId 3)', sent.slice(n0));
  }
  // 3. Choose a console user: the account once, with its two versions; one tick
  { const sent = [], server = {...h.sandbox.SaveDemo.create('download').state,news:{phone:true,discord:true},whatsNew:null};
    server.job = {...(server.job || {}),id:7,kind:'download',status:'running',stage:'choose_account',log:[],choice:{accounts:[{owner:'demo',name:'Player',saved:1795709598,new:false,regions:['NA / EU','AU / NZ']},{owner:'friend',name:'Friend_99',saved:1795643199,new:false,regions:['NA / EU']}],others:[],default:'demo',deadline:Math.floor(Date.now() / 1000) + 100}};
    const r = await realPage(server, sent), q = s => r.root.querySelector(s);
    const dd = q('#dd-owner');
    check(dd && dd.attrs['data-value'] === 'demo' && deep(dd).includes('2 game versions: NA / EU, AU / NZ'), 'Twin: Choose a console user: Player once, "2 game versions: NA / EU, AU / NZ"', dd && deep(dd));
    r.click('#dd-owner'); await flush();
    const opts = r.root.querySelectorAll('.dd-option');
    check(opts.length === 2 && !deep(opts[1]).includes('game versions') && r.root.querySelectorAll('.dd-check').length === 1, 'Twin: Friend_99 (one version) as before; one tick', opts.map(o=>deep(o).replace(/\s+/g,' ').trim()));
  }
}
// 0.6.3 (the owner, 2026-12-05): "please join Discord ... only one time ... animated, very nice, attractive" (everyone),
// "make me on my tool notification when someone joined, like it pops up like ring ... and the count was joining every day"
// (owner copy only), and "if someone want to switch account its not visible for him at all ... and better fonts!" (the
// account bar on top of every step page, the sidebar card right under the steps).
async function memberChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const KEYS = ['dcwEyebrow','dcwTitle','dcwLead','dcwHelp','dcwHelpD','dcwBugs','dcwBugsD','dcwSoon','dcwSoonD','dcwSaves','dcwSavesD','dcwJoin','dcwLater','dcwOnce','abTitle','abPsn','abNone','abSwitch'];
  const h = createHarness(), EN = h.sandbox.UI_COPY.en;
  // 1. the texts, in every language
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    const T = h.sandbox.UI_COPY[lang];
    check(KEYS.every(k=>typeof T[k] === 'string' && T[k].trim() && !T[k].includes('undefined')), `${lang}: Discord welcome and account bar texts`);
    check(T.abPsn.includes('{ps5}'), `${lang}: the account bar names the PS5`);
    if (lang !== 'en') check(['dcwTitle','dcwLead','dcwHelpD','dcwBugsD','dcwSoonD','dcwJoin','dcwLater','dcwOnce','abNone','abSwitch','abTitle'].every(k=>T[k] !== EN[k]), `${lang}: translated, not English`);
  }
  // 2. the demo shows neither unless asked (?dcw=1, ?mb=1), on every step
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    h.language(lang); const T = h.sandbox.UI_COPY[lang];
    for (const sc of ['connect','download','edit','upload']) {
      h.scenario(sc);
      check(!h.root.querySelector('.dcw-card') && !h.root.querySelector('#nav-members') && !h.root.querySelector('.mb-pop') && !h.root.querySelector('.mb-panel'), `${lang} demo ${sc}: no Discord welcome, no members card`);
      const bar = h.root.querySelector('.acct-bar'), btn = h.root.querySelector('#switch-account-top');
      if (sc === 'connect') { check(!bar, `${lang} demo connect (not paired): no account bar`); continue; }
      const none = sc === 'download';
      check(bar && cls(bar).includes('none') === none && deep(bar).includes(none ? T.abNone : 'Player') && deep(bar).includes(T.abPsn.replace('{ps5}','PS5 · Living Room'))
        && btn && btn.attrs['data-action'] === 'openView' && btn.attrs['data-view'] === 'accounts' && deep(btn).includes(none ? T.chooseAccount : T.abSwitch),
        `${lang} demo ${sc}: the account bar on top: ${none ? 'no account yet, Choose account' : 'Player, Switch account'}`);
      const side = h.root.querySelector('.sidebar'), at = side.children.findIndex(c=>c.querySelector('.steps'));
      const card = side.children[at + 1];
      check(at >= 0 && card && card.querySelector('#switch-account') && card.querySelector('.acct-card') && deep(card).includes(T.abTitle)
        && deep(card.querySelector('#switch-account')).includes(none ? T.chooseAccount : T.abSwitch), `${lang} demo ${sc}: the sidebar account card right under the steps, in this language`);
    }
  }
  h.language('en'); h.scenario('edit'); h.click('#switch-account-top');
  check(h.root.querySelector('#screen-title')?.textContent === 'Switch account' && !h.root.querySelector('.acct-bar'), 'the top Switch account opens the account list (the bar steps aside there)');
  check(h.fetches.length === 0, 'Discord welcome, members and account bar demo: zero requests');

  // 3. the Discord welcome against engine-shaped state: after What's new, once, Join or Maybe later, remembered by the engine
  const realPage = async(server, sent, extra = ()=>null) => {
    const r = createHarness(false); await flush();
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') {
        const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        const out = extra(url, body);
        if (out) return out;
        if (url === '/api/open_discord') return {ok:true,json:async()=>({ok:true})};
        if (url === '/api/news_seen' && body.id === 'discord') server.news = {...server.news,discord:true};
        if (url === '/api/news_seen' && body.id === 'whatsnew') server.whatsNew = null;
      }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    r.poll = async() => { const i = r.timeouts.findLastIndex(t=>t.ms === 1000); if (i >= 0) await r.timeouts.splice(i,1)[0].fn(); await flush(); await flush(); };
    await r.poll(); r.language('en'); await flush();
    return r;
  };
  { const sent = [], server = {...h.sandbox.SaveDemo.create('download').state,news:{phone:true,discord:false},whatsNew:{version:'0.6.3',notes:[{v:'0.6.3',items:[{tag:'New',text:'Join our Discord'}]}]}};
    const r = await realPage(server, sent), q = s => r.root.querySelector(s);
    check(q('.wn-card') && !q('.dcw-card'), "Real: What's new comes first, the Discord welcome waits");
    // 0.6.3, the owner: "all the new pop up it flashes like 2 times": a redraw must not start a popup's entrance again
    check(q('.wn-card')?.attrs.style === '--pop:-0.00s' && q('.wn-scrim')?.attrs.style === '--pop:-0.00s', "Real: What's new starts its entrance (--pop 0)", q('.wn-card')?.attrs.style);
    r.advance(400); server.limits = {...(server.limits || {}),left:5}; await r.poll();      // the state changes: the page draws again
    check(q('.wn-card')?.attrs.style === '--pop:-0.40s' && q('.wn-scrim')?.attrs.style === '--pop:-0.40s', "Real: a redraw 0.4 s later continues What's new's entrance (--pop -0.4 s), no second flash", q('.wn-card')?.attrs.style);
    r.click('.wn-card [data-action="wnClose"]'); await flush(); await r.poll();
    const card = q('.dcw-card');
    check(card && card.attrs.role === 'dialog' && card.attrs['aria-modal'] === 'true' && q('#dcw-title')?.textContent === EN.dcwTitle
      && r.root.querySelectorAll('.dcw-list li').length === 4 && [EN.dcwHelp,EN.dcwBugs,EN.dcwSoon,EN.dcwSaves,EN.dcwOnce].every(x=>deep(card).includes(x))
      && deep(q('.dcw-join')).includes(EN.dcwJoin) && deep(q('.dcw-later')).includes(EN.dcwLater) && q('.dcw-hero') && r.root.querySelectorAll('.dcw-ring').length === 3,
      'Real: then the Discord welcome: logo with rings, 4 reasons, Join the Discord, Maybe later, "only once"');
    check(q('.dcw-card')?.attrs.style === '--pop:-0.00s' && q('.dcw-scrim')?.attrs.style === '--pop:-0.00s', 'Real: the welcome starts its entrance (--pop 0)', q('.dcw-card')?.attrs.style);
    r.advance(2000); server.limits = {...(server.limits || {}),left:11}; await r.poll();   // something changed: the page draws again
    check(q('.dcw-card')?.attrs.style === '--pop:-2.00s' && q('.dcw-scrim')?.attrs.style === '--pop:-2.00s', 'Real: a redraw 2 s later does not play the entrance again (--pop -2 s: it stays finished)', q('.dcw-card')?.attrs.style);
    const n0 = sent.length;
    r.click('.dcw-join'); await flush(); await flush(); await flush();
    const after = sent.slice(n0).map(p=>p.url + (p.body.id ? ':' + p.body.id : ''));
    check(JSON.stringify(after) === JSON.stringify(['/api/open_discord','/api/news_seen:discord']) && Object.keys(sent[n0].body).length === 0 && !q('.dcw-card'),
      'Real: Join the Discord opens the fixed invite (no address sent) and the engine remembers it', after);
    await r.poll(); await r.poll();
    check(!q('.dcw-card') && server.news.discord === true, 'Real: never again after that');
  }
  { const sent = [], server = {...h.sandbox.SaveDemo.create('edit').state,news:{phone:true,discord:false}};
    const r = await realPage(server, sent), q = s => r.root.querySelector(s);
    check(q('.dcw-card') && q('.acct-bar'), 'Real: no What’s new: the welcome shows at once (over the page)');
    r.click('.dcw-later'); await flush(); await flush();
    check(!q('.dcw-card') && sent.filter(p=>p.url !== '/api/state').map(p=>p.url + ':' + p.body.id).join() === '/api/news_seen:discord', 'Real: Maybe later: only remembered, Discord not opened', sent);
    server.news = {phone:true,discord:false};       // an engine that did not save it (disk full): the page still does not show it again this time
    await r.poll();
    check(!q('.dcw-card'), 'Real: closed stays closed while the page is open');
  }
  { const sent = [], server = {...h.sandbox.SaveDemo.create('edit').state,news:{phone:true,discord:false},job:{...h.sandbox.SaveDemo.create('edit').state.job,id:7,kind:'download',status:'running',stage:'downloading'}};
    const r = await realPage(server, sent);
    check(!r.root.querySelector('.dcw-card'), 'Real: never during a task');
  }

  // 4. new members (owner copy): a bell and a popup for each new account, today's count, the last 7 days, Seen
  { const sent = [], t0 = Math.floor(1795400000000 / 1000);
    const P = (id, name, ago) => ({id,name,at:t0 - ago});
    const mk = (today, nw = [], top = 90) => ({on:true,today,days:[0,0,0,21,18,12,today].map((n,i)=>({d:`2026-11-0${i + 1}`,n})),total:88 + today,
      latest:[...nw].reverse().concat([P(90,'OldFriend',7200)]),new:nw,newCount:nw.length,newTop:nw.length ? nw.at(-1).id : top,at:t0});
    const server = {...h.sandbox.SaveDemo.create('edit').state,news:{phone:true,discord:true},members:mk(2)};
    let oscs = 0;
    const r = await realPage(server, sent, (url, body) => {
      if (url === '/api/members_seen') { server.members = {...server.members,new:[],newCount:0,newTop:body.id}; return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))}; }
      return null;
    }), q = s => r.root.querySelector(s);
    r.sandbox.AudioContext = class { constructor() { this.state = 'running'; this.currentTime = 0; this.destination = {}; } resume() {}
      createOscillator() { oscs++; return {type:'',frequency:{value:0},connect() {},start() {},stop() {}}; }
      createGain() { return {gain:{setValueAtTime() {},exponentialRampToValueAtTime() {}},connect() {}}; } };
    const card = () => q('#nav-members');
    check(card() && card().attrs['data-action'] === 'mbOpen' && deep(card()).includes('2 joined today') && deep(card()).includes('90 members')
      && card().querySelectorAll('.mb-bars i').length === 7 && !q('.mb-badge') && !q('.mb-pop') && oscs === 0,
      'Real owner copy: the menu card: 2 joined today, 90 members, 7 bars; nothing new, no bell');
    const side = q('.sidebar'), at = side.children.findIndex(c=>c.id === 'nav-discord');
    check(side.children[at + 1]?.id === 'nav-members', 'Real owner copy: the members card right under Join the Discord');
    server.members = mk(3, [P(91,'NeonRider',5)]);
    await r.poll();
    check(q('.mb-pop') && deep(q('.mb-pop')).includes('New member joined!') && deep(q('.mb-pop')).includes('NeonRider') && deep(q('.mb-pop')).includes('3 today')
      && q('.mb-badge')?.textContent === '1' && cls(card()).includes('has-new') && oscs === 8, 'Real owner copy: someone joins: the bell rings (4 notes), a popup names them, a red 1 on the card', oscs);
    await r.poll();
    check(oscs === 8, 'Real owner copy: the same account rings only once');
    r.click('.mb-pop [data-action="mbPopClose"]'); await r.poll();
    check(!q('.mb-pop') && q('.mb-badge')?.textContent === '1', 'Real owner copy: closing the popup keeps the red count until the list is opened');
    server.members = mk(5, [P(91,'NeonRider',60),P(92,'ViceKid',20),P(93,'LuciaFan',3)]);
    await r.poll();
    check(deep(q('.mb-pop')).includes('2 new members joined!') && deep(q('.mb-pop')).includes('LuciaFan, ViceKid') && !deep(q('.mb-pop')).includes('NeonRider')
      && q('.mb-badge')?.textContent === '3' && oscs === 16, 'Real owner copy: two more: one bell, the popup names only the two new ones, the card counts 3');
    r.advance(31000); await flush();
    check(!q('.mb-pop'), 'Real owner copy: the popup goes away by itself after 30 s');
    const n0 = sent.length;
    r.click('#nav-members'); await flush(); await flush(); await flush();
    const panel = q('.mb-panel');
    check(panel && q('#mb-title')?.textContent === 'New members' && deep(panel).includes('joined today') && r.root.querySelectorAll('.mb-col').length === 7
      && cls(r.root.querySelectorAll('.mb-col')[6]).includes('today') && r.root.querySelectorAll('.mb-stats b').map(b=>b.textContent).join() === '56,93' && q('.mb-big b')?.textContent === '5'
      && r.root.querySelectorAll('.mb-list li').length === 4 && r.root.querySelectorAll('.mb-list .mb-new').length === 3,
      'Real owner copy: the list: today big, 7 day bars (today last), the week, the total, newest names with NEW on the 3');
    check(sent.slice(n0).some(p=>p.url === '/api/members_seen' && p.body.id === 93) && !q('.mb-badge'), 'Real owner copy: opening the list marks them seen (up to the newest)', sent.slice(n0));
    r.click('.mb-panel [data-action="mbClose"]'); await flush();
    check(!q('.mb-panel') && card(), 'Real owner copy: Close');
    await r.poll();
    check(oscs === 16 && !q('.mb-pop'), 'Real owner copy: no bell again for seen accounts');
    server.members = null; await r.poll();
    check(!card() && !q('.mb-pop'), "Real users' copy (members null): no card, no popup, no bell");
    check(!sent.some(p=>!['/api/members_seen','/api/news_seen','/api/state'].includes(p.url)), 'Real: members sends nothing else', sent.map(p=>p.url));
  }
}
// Save Doctor (2026-12-05 Trial; the owner: "in its own glowing tab with Fix your save under it, not mixed with the
// editor"): the menu card in every language and on every screen, the scan, the cards, "Stuck on a mission?", Fix all and
// before / after in the demo, the real transport (POST /api/doctor, /api/doctor_fix, the scan again after the job), and
// the page with no save downloaded.
async function doctorChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const h = createHarness(), D = h.sandbox.SaveDemo, EN = h.sandbox.UI_COPY.en;
  const tv = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => k in v ? String(v[k]) : m);
  // 1. the card: its own, right under Join the Discord (not in Tools, not in the steps), on every screen, in every language
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    h.language(lang); const T = h.sandbox.UI_COPY[lang];
    for (const sc of ['edit','connect','download','upload','history','patching']) {
      h.scenario(sc);
      const card = h.root.querySelector('#nav-doctor'), side = h.root.querySelector('.sidebar');
      const at = side ? side.children.findIndex(c=>c.id === 'nav-doctor') : -1;
      check(card && card.attrs['data-action'] === 'openView' && card.attrs['data-view'] === 'doctor' && cls(card).includes('doctor-card')
        && deep(card).includes(T.docName) && deep(card).includes(T.docTag) && !card.querySelector('.trial-chip')
        && at > 0 && side.children[at - 1].id === 'nav-discord' && !card.closest('.nav-list'),
        `${lang}/${sc}: the Save Doctor card (Fix your save, Trial) sits on its own under Join the Discord`);
    }
    check(lang === 'en' || ['docName','docTag','docIntro','docHealthy','docStuck','docFixAll','docTrialNote'].every(k=>T[k] && T[k] !== EN[k]), `${lang}: Save Doctor copy translated`);
    check(lang === 'en' || ['docChkWardrobe','docHideT','docHideD','docDo_hidden','docSitWardrobe'].every(k=>T[k] && T[k] !== EN[k]), `${lang}: Save Doctor hidden clothes copy translated`);
    for (const sc of ['doctor','doctor_scan','doctor_healthy','doctor_fixed']) {
      h.scenario(sc);
      check(h.root.querySelector('#screen-title').textContent === T.docTag && h.root.querySelector('.doc-page') && !h.root.innerHTML.includes('undefined')
        && cls(h.root.querySelector('#nav-doctor')).includes('active'), `${lang}/${sc}: the Save Doctor page (its title Fix your save, card lit)`);
    }
  }
  h.language('en');
  // 2. the demo: open it from the edit page; the scan shows, then the result
  h.scenario('edit'); h.click('#nav-doctor');
  check(h.root.querySelector('#screen-title').textContent === EN.docTag && h.root.querySelector('.doc-monitor') && cls(h.root.querySelector('.doc-monitor')).includes('scan')
    && deep(h.root.querySelector('.doc-monitor')).includes(EN.docScanning) && h.root.querySelectorAll('.doc-checks li').length === 8
    && deep(h.root.querySelectorAll('.doc-checks li')[2]).includes(EN.docChkWardrobe) && deep(h.root.querySelectorAll('.doc-checks li')[3]).includes(EN.docChkVariants), 'Demo: opening Save Doctor scans (Checking your save…, 8 checks, the wardrobe third, weapon variants fourth)');
  h.advance(2000); await flush();
  const mon = h.root.querySelector('.doc-monitor');
  check(mon && cls(mon).includes('bad') && deep(mon).includes(tv(EN.docMany,{n:5})) && deep(mon).includes(tv(EN.docCanFix,{n:4})), 'Demo: 5 problems found, 4 can be fixed now');
  // 0.6.0: the save health score (as engine _score: structure 20, story 20, hidden clothes 20, trackers 22, watch tip 5), what was checked
  const scoreEl = mon.querySelector('.doc-score');
  check(scoreEl && deep(scoreEl).includes(EN.docScoreLbl) && deep(scoreEl).includes('13') && cls(scoreEl).includes('bad'), 'Demo: Save health 13/100, red');
  const chk = h.root.querySelectorAll('.doc-checked li');
  check(chk.length === 8 && deep(chk[0]).includes(EN.docChkStructure) && cls(chk[0]).includes('bad') && deep(chk[2]).includes(EN.docChkWardrobe) && cls(chk[2]).includes('bad')
    && deep(chk[3]).includes(EN.docChkVariants) && cls(chk[3]).includes('ok')
    && deep(chk[4]).includes('2') && cls(chk[5]).includes('ok') && cls(chk[6]).includes('tip') && cls(chk[7]).includes('ok'), 'Demo: 8 checks listed: problems red, the watch tip yellow, clean ones green');
  const fixAll = h.root.querySelector('[data-action="docFixAll"]');
  check(fixAll && fixAll.textContent === tv(EN.docFixAll,{n:4}) && !fixAll.disabled, 'Demo: Fix all (4)');
  const all5 = h.root.querySelectorAll('.doc-card');
  check(all5.length === 6 && cls(all5[5]).includes('tip') && all5.slice(0,5).every(c=>cls(c).includes('bad')), 'Demo: 6 cards, problems first, the tip last');
  // 0.6.0: a broken save structure first, with Fix and its Details
  check(deep(all5[0]).includes(EN.docBrk_registry) && deep(all5[0]).includes(EN.docBrkD) && all5[0].querySelector('[data-action="docFix"]'), 'Demo: the broken structure card is first, says what broke, with Fix');
  const more = all5[0].querySelector('.doc-more');
  check(more && deep(more).includes(EN.docDetails) && deep(more).includes('Lucia') && deep(more).includes(tv(EN.docItems,{n:2})) && deep(more).includes(tv(EN.docDo_registry,{n:2}))
    && deep(more).includes('broken:registry:0'), 'Demo: Details: where, how many, what Fix does, the code');
  check(all5.every(c=>c.querySelector('.doc-more')) && deep(all5[4].querySelector('.doc-more')).includes(EN.docNoFixHere), 'Demo: every card has Details; a card without Fix says so');
  const copyBtn = h.root.querySelector('[data-action="docCopy"]');
  check(copyBtn && copyBtn.textContent === EN.docCopy, 'Demo: Copy report is offered with the result');
  const cards = all5.slice(1);
  check(deep(cards[0]).includes(tv(EN.docStoryT,{who:'Lucia'})) && deep(cards[0]).includes(tv(EN.docStoryD,{n:13,of:13,mission:'Bird in the Hand'})) && deep(cards[0]).includes(tv(EN.docKept,{n:1})),
    'Demo: the story card says who, how many, which mission, and that the worn piece stays');
  // 2026-12-06: bought clothes the wardrobe hides (a user on Discord, after "unlock all clothes")
  check(deep(cards[1]).includes(tv(EN.docHideT,{who:'Lucia',n:48})) && deep(cards[1]).includes(EN.docHideD) && cards[1].querySelector('[data-action="docFix"]')?.textContent === EN.docFix
    && deep(cards[1].querySelector('.doc-more')).includes(tv(EN.docDo_hidden,{n:48})) && deep(cards[1].querySelector('.doc-more')).includes('hidden:0'),
    'Demo: the hidden clothes card says who and how many, with Fix (Shows 48 pieces in the wardrobe)');
  check(deep(cards[2]).includes(tv(EN.docTrackT,{car:'Dinka Chavos XS'})) && deep(cards[2]).includes('NE 15th Street Garage') && cards[2].querySelector('[data-action="docFix"]'),
    'Demo: the tracker card names the car and its garage, with Fix');
  check(!cards[3].querySelector('[data-action="docFix"]') && deep(cards[3]).includes(EN.docTrackPark), 'Demo: a car not parked in a garage has no Fix, it says park it first');
  check(cards[4].querySelector('[data-action="docFix"]')?.textContent === EN.docTakeOut && deep(cards[4]).includes(tv(EN.docWatchT,{who:'Jason',n:3})), 'Demo: the watch tip says Take them out');
  // 3. Stuck on a mission?
  const chips = h.root.querySelectorAll('.doc-chip');
  check(chips.length === 11 && deep(h.root.querySelector('.doc-stuck')).includes(EN.docStuck) && chips.some(c=>c.attrs['data-k'] === 'wardrobe' && deep(c).includes(EN.docSitWardrobe)),
    'Demo: Stuck on a mission? with 6 missions, any other mission and 4 situations');
  const stuck = async(k) => { h.dispatch('click', h.root.querySelectorAll('.doc-chip').find(c=>c.attrs['data-k'] === k)); await flush(); return h.root.querySelector('.doc-stuck-res'); };
  let res = await stuck('birdinthehand');
  check(res && deep(res).includes(tv(EN.docStuckFound,{n:1})) && h.root.querySelectorAll('.doc-card').filter(c=>cls(c).includes('hit')).length === 1
    && h.root.querySelectorAll('.doc-card').filter(c=>cls(c).includes('dim')).length === 5, 'Stuck: Bird in the Hand marks the story card, the others dim');
  res = await stuck('modshop');
  check(res && deep(res).includes(tv(EN.docStuckFound,{n:2})), 'Stuck: A mod shop will not take my car marks both tracker cards');
  res = await stuck('thrillbillies');
  check(res && deep(res).includes(EN.docStuckDone) && cls(res).includes('ok'), 'Stuck: a mission already finished says so');
  res = await stuck('hideout');
  check(res && deep(res).includes(tv(EN.docStuckFound,{n:1})), 'Stuck: A hideout watch did not count marks the watch tip');
  res = await stuck('wardrobe');
  check(res && deep(res).includes(tv(EN.docStuckFound,{n:1})) && h.root.querySelectorAll('.doc-card').filter(c=>cls(c).includes('hit')).length === 1
    && cls(h.root.querySelectorAll('.doc-card')[2]).includes('hit'), 'Stuck: Bought clothes are not in the wardrobe marks the hidden clothes card');
  res = await stuck('creditcheck');
  check(res && deep(res).includes(EN.docStuckDone), 'Stuck: Credit Check done');
  res = await stuck('load');
  check(res && deep(res).includes(tv(EN.docStuckFound,{n:1})) && h.root.querySelectorAll('.doc-card').filter(c=>cls(c).includes('hit')).length === 1
    && cls(h.root.querySelectorAll('.doc-card')[0]).includes('hit'), 'Stuck: The save will not load marks the broken structure card');
  res = await stuck('load');
  check(!res && !h.root.querySelectorAll('.doc-card').some(c=>cls(c).includes('dim')), 'Stuck: the same chip again clears the pick');
  // 4. Fix all (demo): before / after, then Go to upload
  h.click('[data-action="docFixAll"]'); await flush();
  const after = h.root.querySelector('.doc-after');
  check(after && deep(after).includes(EN.docFixedT) && after.querySelectorAll('.ba').length === 2 && deep(after.querySelector('.before')).includes('5') && deep(after.querySelector('.after')).includes('1')
    && after.querySelectorAll('.doc-fixed li').length === 4 && deep(after).includes(tv(EN.docHideT,{who:'Lucia',n:48})), 'Demo: Fix all shows Save fixed, before 5 and after 1, the 4 things fixed (the hidden clothes too)');
  check(deep(h.root.querySelector('.doc-score')).includes('75'), 'Demo: after the fix the health goes up (75/100: a tracker 20, the watch tip 5)');
  check(h.root.querySelectorAll('.doc-card').length === 2 && !h.root.querySelector('[data-action="docFixAll"]'), 'Demo: after the fix only the car to park and the tip are left');
  check(deep(h.root.querySelector('#nav-doctor')).includes('1'), 'Demo: the menu card shows 1 problem left');
  h.click('[data-action="docUpload"]'); await flush();
  check(!h.root.querySelector('.doc-page') && !cls(h.root.querySelector('#nav-doctor')).includes('active'), 'Demo: Go to upload leaves Save Doctor');
  // 5. a healthy save, the other save, and no save yet
  h.scenario('doctor_healthy');
  check(cls(h.root.querySelector('.doc-monitor')).includes('ok') && deep(h.root.querySelector('.doc-monitor')).includes(EN.docHealthy) && !h.root.querySelector('.doc-card') && !h.root.querySelector('[data-action="docFixAll"]'),
    'Demo: a healthy save says Your save is healthy, no cards, no Fix all');
  check(h.root.querySelectorAll('.doc-slot').length === 2 && !h.root.querySelectorAll('.doc-slot').some(s=>/sce_sdmemory/.test(JSON.stringify(s.attrs))) && h.root.querySelectorAll('.doc-slot').filter(s=>s.attrs['aria-checked'] === 'true').length === 1, 'Demo: the two normal saves to pick (0.7.1: the demo Autosave stays hidden here too), one picked');
  h.dispatch('click', h.root.querySelectorAll('.doc-slot').find(s=>s.attrs['aria-checked'] === 'false')); await flush();
  check(cls(h.root.querySelector('.doc-monitor')).includes('scan'), 'Demo: picking the other save scans it');
  h.scenario('download'); h.click('#nav-doctor');
  check(h.root.querySelector('.doc-empty') && deep(h.root.querySelector('.doc-empty')).includes(EN.docNoSave), 'No save downloaded: Save Doctor says download first');
  check(h.root.querySelector('.doc-empty [data-action="download"]') && deep(h.root.querySelector('.doc-empty')).includes(EN.docNoSaveWhy), 'No save downloaded: Save Doctor has a Download button and says why');
  h.scenario('doctor_fixed');
  check(h.root.querySelector('.doc-after') && h.root.querySelector('[data-action="docUpload"]'), 'Scene doctor_fixed: before / after with Go to upload');
  // 6. the real transport: POST /api/doctor {slot}, then /api/doctor_fix {slot, ids} and, when the job is done, the scan again
  { const sent = [], r = createHarness(false); await flush();
    let server = r.sandbox.SaveDemo.create('edit').state, scans = 0;
    const fixed = ['broken:registry:0','story:ch5start:0','hidden:0','tracker:bb543995'];
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') {
        const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        if (url === '/api/doctor') { scans++; return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.doctor(body.slot, scans > 1 ? fixed : [])))}; }
        if (url === '/api/doctor_fix') { server = {...server, job:{...server.job, id:2, kind:'patch', status:'running', stage:'patching'}}; return {ok:true,json:async()=>({job:2})}; }
        return {ok:true,json:async()=>({})};
      }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    await r.timeouts.pop().fn(); await flush();
    r.click('#nav-doctor'); await flush();
    const first = sent.filter(p=>p.url === '/api/doctor');
    check(first.length === 1 && server.slots.some(s=>s.file === first[0].body.slot) && Object.keys(first[0].body).join() === 'slot', 'Save Doctor posts /api/doctor {slot} once');
    check(cls(r.root.querySelector('.doc-monitor')).includes('scan'), 'Real: the scan shows while it is short');
    r.advance(2000); await flush();
    check(deep(r.root.querySelector('.doc-monitor')).includes(tv(EN.docMany,{n:5})), 'Real: then the result');
    r.click('[data-action="docFixAll"]'); await flush(); await flush();
    const fx = sent.filter(p=>p.url === '/api/doctor_fix');
    check(fx.length === 1 && fx[0].body.slot === first[0].body.slot && JSON.stringify(fx[0].body.ids) === JSON.stringify(fixed), 'Fix all posts /api/doctor_fix {slot, ids} with what Fix all covers');
    check(!r.root.querySelector('.doc-page'), 'Real: the fix shows the task while it runs');
    server = {...server, readyToUpload:true, job:{...server.job, status:'done', stage:'ready_to_upload'}, slots:server.slots.map(s=>s.file === fx[0].body.slot ? {...s, modified:true, changes:[{kind:'doctor',from:0,to:2}]} : s)};
    await r.timeouts.pop().fn(); await flush(); await flush();
    check(sent.filter(p=>p.url === '/api/doctor').length === 2, 'Real: when the fix is done Save Doctor scans again');
    r.advance(2000); await flush();
    const a = r.root.querySelector('.doc-after');
    check(a && deep(a.querySelector('.before')).includes('5') && deep(a.querySelector('.after')).includes('1'), 'Real: before / after from the scan again');
    check(!sent.some(p=>!['/api/doctor','/api/doctor_fix'].includes(p.url)), 'Real: Save Doctor sends nothing else'); }
  // 7. the change label (History, Review): Save Doctor fix
  const app = fs.readFileSync(path.join(here,'app.js'),'utf8');
  check(app.includes("doctor:'docKind'") && app.includes("doctor:'pulse'"), 'the change kind doctor has its label and icon');
  check((app.match(/\bsetTimeout\s*\(/g) || []).length === 1 && (app.match(/\bsetInterval\s*\(/g) || []).length === 1, 'Save Doctor adds no timer (the page tick ends the scan)');
  console.log('PASS: Save Doctor (own glowing card in 10 languages, scan, cards, Stuck on a mission?, Fix all, before / after, healthy save, no save yet, real transport).');
}
// Share with Friends (Trial, 2026-12-06; the owner: "highly visible ... a premium gradient and a friends icon", "three simple
// options", "Import to PS5", "animated when it's sending between the friends"): its own card under Community saves in every
// language, the three options, a send (the two people and the flying save, Check -> Send -> Code, the code as tiles, Copy,
// Your codes, Take back), Receive (the code typed as XXXX-XXXX, the save it replaces, Import to PS5, the steps), the demo
// with no request, and the real transport (POST /api/friend_sent, friend_send {slot} / {source}, friend_get {code, slot},
// friend_delete {code}); a friend job's error stays on this page; when it is done the Upload screen says whose save it is.
async function friendsChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const nowStep = x => x.root.querySelectorAll('.fr-steps li').find(li=>cls(li).includes('now')) || null;
  const h = createHarness(), D = h.sandbox.SaveDemo, EN = h.sandbox.UI_COPY.en;
  const KEYS = ['frName','frTag','frTitle','frIntro','frOptPs5','frOptPs5D','frOptFile','frOptFileD','frOptGet','frOptGetD','frHow1','frHow2','frHow3','frPrivacy','frYourCodes','frCopy','frTakeBack',
    'frCodeReady','frCodeReadyD','frShareAnother','frUntil','frPickSave','frBrowseT','frBrowseD','frSending','frMakeCode','frStCheck','frStSend','frStGet','frStBackup','frStSwap','frStPs5','frImporting','frSafe',
    'frCodeLabel','frInto','frImport','frNoPs5','frNoPs5D','frNoPs5Get','frGetSaves','frArrivedT','frArrivedD','frCopied','frTookBack'];
  // 1. the card: its own, right under Community saves, on every screen, in every language; the page in every scene
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    h.language(lang); const T = h.sandbox.UI_COPY[lang];
    for (const sc of ['edit','connect','download','upload','community']) {
      h.scenario(sc);
      const card = h.root.querySelector('#nav-friends'), side = h.root.querySelector('.sidebar');
      const at = side ? side.children.findIndex(c=>c.id === 'nav-friends') : -1;
      check(card && card.attrs['data-action'] === 'openView' && card.attrs['data-view'] === 'friends' && cls(card).includes('fr-card') && card.querySelector('.fr-logo svg')
        && deep(card).includes(T.frName) && deep(card).includes(T.frTag) && !card.querySelector('.trial-chip') && at > 0 && side.children[at - 1].id === 'nav-community',
        `${lang}/${sc}: the Share with Friends card (friends icon, Trial) sits on its own under Community saves`);
    }
    check(lang === 'en' || KEYS.every(k=>typeof T[k] === 'string' && T[k].trim() && T[k] !== EN[k]), `${lang}: Share with Friends is translated`);
    check(['friend_no_code','friend_too_many_tries','friend_too_many_shares'].every(k=>T.errors[k] && (lang === 'en' || T.errors[k] !== EN.errors[k]))
      && ['friend_get','friend_check','friend_backup'].every(k=>T.stages[k] && (lang === 'en' || T.stages[k] !== EN.stages[k])), `${lang}: its errors and steps are translated`);
    for (const sc of ['friends','friends_ps5','friends_code','friends_get','friends_receive']) {
      h.scenario(sc);
      check(h.root.querySelector('.fr-page') && h.root.querySelector('#screen-title') && !h.root.innerHTML.includes('undefined') && !h.root.innerHTML.includes('{') && cls(h.root.querySelector('#nav-friends')).includes('active'),
        `${lang}/${sc}: the Share with Friends page (card lit, no text left out)`);
    }
    h.scenario('friends');
    check(h.root.querySelectorAll('.fr-opt').length === 3 && [T.frOptPs5,T.frOptFile,T.frOptGet].every((x,i)=>deep(h.root.querySelectorAll('.fr-opt')[i]).includes(x)), `${lang}: three options, in order`);
  }
  h.language('en');
  const before = h.fetches.length;
  // 2. the three options and Your codes
  h.scenario('friends'); await flush();
  check(['ps5','file','get'].every(k=>h.root.querySelector(`.fr-opt[data-k="${k}"]`)?.attrs['data-action'] === 'frMode'), 'Home: Share from My PS5, Upload a PS5 Save, Receive from a Friend');
  check(h.root.querySelectorAll('.fr-row').length === 2 && deep(h.root.querySelector('.fr-row')).includes('P4ZD-8KQM'), 'Home: Your codes lists the codes that still work (XXXX-XXXX)');
  check(h.root.querySelector('.fr-card .fr-badge') && deep(h.root.querySelector('.fr-card .fr-badge')).includes('2'), 'Card: how many codes still work');
  h.click('.fr-row [data-action="frDel"]'); await flush();
  check(h.root.querySelector('[data-action="frDelYes"]') && h.root.querySelector('[data-action="frDelNo"]'), 'Take back asks first');
  h.click('[data-action="frDelYes"]'); await flush(); await flush();
  check(h.root.querySelectorAll('.fr-row').length === 1, 'Take back: the code is gone from the list');
  // 3. Share from My PS5: the PS5 user, the saves (no Autosave), pick, Make my code -> the animation -> the code
  h.click('.fr-opt[data-k="ps5"]'); await flush();
  const saves = h.root.querySelectorAll('.fr-save');
  check(saves.length === 2 && !h.root.innerHTML.includes('(Autosave)') && h.root.querySelector('.fr-saves').attrs.role === 'radiogroup', 'My PS5: the saves of the download (the Autosave stays hidden)');
  check(h.root.querySelector('[data-action="frHome"]') && !h.root.querySelector('.fr-opts'), 'My PS5: Back goes to the three options');
  // 0.7.6 (owner: "u cant share saves on ur pc? like add from folder?"): both ways are tabs on top of the share box
  { const tabs = h.root.querySelectorAll('.fr-src-tab'); check(tabs.length === 2 && tabs[0].dataset.k === 'ps5' && tabs[0].attrs['aria-pressed'] === 'true' && tabs[1].dataset.k === 'file', 'Share: tabs From my PS5 | A save on this PC');
    h.click('.fr-src-tab[data-k="file"]'); await flush(); check(h.root.querySelector('.fr-browse') && h.root.querySelector('.fr-src-tab[data-k="file"]').attrs['aria-pressed'] === 'true', 'Share: the PC tab shows Browse (a folder, ZIP or file)');
    h.click('.fr-src-tab[data-k="ps5"]'); await flush(); check(h.root.querySelectorAll('.fr-save').length === 2, 'Share: back on the PS5 tab'); }
  h.click('.fr-save[data-id="sdimg_SAVEDATASARC0001"]'); await flush();
  check(h.root.querySelector('.fr-save[data-id="sdimg_SAVEDATASARC0001"]').attrs['aria-checked'] === 'true' && !h.root.querySelector('[data-action="frSend"]').disabled, 'My PS5: a save picked, Make my code can');
  h.click('[data-action="frSend"]'); await flush(); await flush();
  check(cls(h.root.querySelector('.fr-beam')).includes('live') && h.root.querySelectorAll('.fr-wire i').length === 6 && nowStep(h), 'Sending: two people, a save flying between them, the steps');
  check(h.root.querySelector('[data-action="frSend"]').disabled && h.root.querySelector('[data-action="frHome"]').disabled, 'Sending: nothing else can be pressed');
  h.advance(1000); await flush();
  check(deep(nowStep(h)).includes(EN.frStSend) && cls(h.root.querySelectorAll('.fr-steps li')[0]).includes('done'), 'Sending: Check done, Send now');
  h.advance(1100); await flush();
  const tiles = h.root.querySelectorAll('.fr-tile');
  check(h.root.querySelector('.fr-sent') && tiles.length === 8 && h.root.querySelector('.fr-dash') && cls(h.root.querySelector('.fr-beam')).includes('done') && h.root.querySelector('.fr-sent [data-action="frCopy"]'), 'Code: eight letter tiles, the save landed, Copy');
  check(deep(h.root.querySelector('.fr-exp')).includes('Works until') && deep(h.root.querySelector('.fr-sent')).includes('24 hours'), 'Code: until when it works, and that it stops after 24 hours');
  check(tiles.every(t=>'ABCDEFGHJKMNPQRSTUVWXYZ23456789'.includes(t.textContent.trim())), 'Code: only letters that cannot be mixed up (no O/0, I/1/L)');
  h.click('[data-action="frAgain"]'); await flush();
  check(h.root.querySelector('.fr-saves') && !h.root.querySelector('.fr-sent'), 'Share another: back to the saves');
  // 4. Upload a PS5 Save: Browse (this PC's folder dialog), then the folder's saves
  h.click('[data-action="frHome"]'); await flush();
  h.click('.fr-opt[data-k="file"]'); await flush(); await flush();
  check(h.root.querySelector('.fr-browse [data-action="frBrowse"]') && deep(h.root.querySelector('.fr-browse')).includes(EN.frBrowseD), 'Upload a PS5 Save: Browse for a folder, ZIP or file on this PC');
  check(h.root.querySelector('[data-action="frSend"]').disabled, 'Upload a PS5 Save: nothing picked, no code yet');
  // 5. Receive: the code typed as XXXX-XXXX, the save it replaces, Import to PS5, the steps, then the Upload screen
  h.scenario('friends_get'); await flush();
  const box = h.root.querySelector('#fr-code');
  check(box && box.value === 'H3RT-9WNB' && h.root.querySelectorAll('.fr-into .fr-save').length === 2 && h.root.querySelector('.fr-safe'), 'Receive: the code, the save it replaces (no Autosave), "your own save is backed up first"');
  box.value = 'ab0cd-2o3l45 i'; h.dispatch('input', box);
  check(box.value === 'ABCD-2345' && h.root.querySelector('[data-action="frImport"]').disabled === false, 'Receive: typed in small letters with mistakes -> ABCD-2345, Import can');
  box.value = 'abc'; h.dispatch('input', box);
  check(box.value === 'ABC' && h.root.querySelector('[data-action="frImport"]').disabled === true, 'Receive: a short code cannot import');
  box.value = 'h3rt9wnb'; h.dispatch('input', box);
  h.click('[data-action="frImport"]'); await flush();
  check(cls(h.root.querySelector('.fr-live .fr-beam')).includes('live') && h.root.querySelectorAll('.fr-live .fr-steps li').length === 5 && h.root.querySelector('.fr-bar[role="progressbar"]'), 'Import: the save flies to you, five steps, a progress bar');
  for (let i = 0; i < 3; i++) { h.advance(1000); await flush(); }
  check(cls(h.root.querySelectorAll('.fr-steps li')[3]).includes('now'), 'Import: Get, Check, Back up done; Your account now');
  h.advance(1000); await flush(); await flush();
  check(!h.root.querySelector('.fr-page'), 'Import: then the usual screens take over (Upload)');
  h.scenario('friends_receive'); await flush();
  check(h.root.querySelector('.fr-live') && cls(h.root.querySelectorAll('.fr-steps li')[1]).includes('now') && cls(h.root.querySelectorAll('.fr-steps li')[0]).includes('done'), 'A running import (job stage friend_check) shows on this page, not the plain task screen');
  check(h.fetches.length === before, 'Share with Friends demo: no request at all');
  // 6. the real transport
  { const sent = [], r = createHarness(false); await flush();
    const server = r.sandbox.SaveDemo.create('edit').state;
    let getAnswer = null;
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') {
        const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        const a = url.replace('/api/','');
        if (a === 'friend_sent') return {ok:true,json:async()=>({items:[]})};
        if (a === 'friend_send') return {ok:true,json:async()=>({code:'K7QM4XPA',exp:1795400000 + 86400,label:'Fresh Start',progress:57.3,made:1795400000})};
        if (a === 'friend_get') return getAnswer || {ok:true,json:async()=>({job:9})};
        return {ok:true,json:async()=>({ok:true})};
      }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    await r.timeouts.pop().fn(); await flush();
    r.click('#nav-friends'); await flush(); await flush();
    check(sent.filter(p=>p.url === '/api/friend_sent').length === 1 && r.root.querySelectorAll('.fr-opt').length === 3, 'Real: opening posts /api/friend_sent once and shows the options');
    r.click('.fr-opt[data-k="ps5"]'); await flush();
    r.click('.fr-save[data-id="sdimg_SAVEDATASARC0001"]'); await flush();
    r.click('[data-action="frSend"]'); await flush(); await flush();
    const fs1 = sent.filter(p=>p.url === '/api/friend_send');
    check(fs1.length === 1 && JSON.stringify(fs1[0].body) === JSON.stringify({slot:'sdimg_SAVEDATASARC0001'}), 'Real: Make my code posts /api/friend_send {slot} once');
    r.advance(2100); await flush();
    check(r.root.querySelectorAll('.fr-tile').length === 8 && deep(r.root.querySelector('.fr-code')).replace(/\s/g,'').startsWith('K7QM'), 'Real: the code shows');
    r.click('[data-action="frHome"]'); await flush();
    check(deep(r.root.querySelector('.fr-mine')).includes('K7QM-4XPA'), 'Real: the new code is in Your codes');
    r.click('.fr-row [data-action="frDel"]'); await flush(); r.click('[data-action="frDelYes"]'); await flush(); await flush();
    const fd = sent.filter(p=>p.url === '/api/friend_delete');
    check(fd.length === 1 && JSON.stringify(fd[0].body) === JSON.stringify({code:'K7QM4XPA'}) && !r.root.querySelector('.fr-mine'), 'Real: Take back posts /api/friend_delete {code}');
    r.click('.fr-opt[data-k="get"]'); await flush();
    const box2 = r.root.querySelector('#fr-code'); box2.value = 'k7qm-4xpa'; r.dispatch('input', box2);
    r.click('.fr-into .fr-save[data-id="sdimg_SAVEDATASARC0002"]'); await flush();
    { const k = r.root.querySelector('#ss-sure'), I = r.root.querySelector('[data-action="frImport"]');   // 0.8.8: an important save goes only after the tick
      if (k) { check(I.disabled, 'Real: Import waits for the tick'); k.checked = true; r.dispatch('change', k); } }
    r.click('[data-action="frImport"]'); await flush(); await flush();
    const fg = sent.filter(p=>p.url === '/api/friend_get');
    check(fg.length === 1 && JSON.stringify(fg[0].body) === JSON.stringify({code:'K7QM4XPA',slot:'sdimg_SAVEDATASARC0002'}), 'Real: Import to PS5 posts /api/friend_get {code, slot} once');
    // the engine's job: running (this page shows its steps), then an error (shown here, Try again), then done (Upload screen)
    server.job = {...server.job,id:9,kind:'friend',status:'running',stage:'friend_backup',log:[]};
    await r.timeouts.pop().fn(); await flush();
    check(r.root.querySelector('.fr-live') && cls(r.root.querySelectorAll('.fr-steps li')[2]).includes('now'), 'Real: the friend job shows its steps on this page (Back up now)');
    server.job = {...server.job,status:'error',error:{code:'friend_no_code',detail:''}};
    await r.timeouts.pop().fn(); await flush();
    check(r.root.querySelector('.fr-page') && deep(r.root.querySelector('.fr-page .banner')).includes(EN.errors.friend_no_code) && r.root.querySelector('[data-action="frErrOk"]'), 'Real: a wrong code is said on this page, with Try again');
    r.click('[data-action="frErrOk"]'); await flush();
    check(!r.root.querySelector('.fr-page .banner') && r.root.querySelector('#fr-code'), 'Real: Try again: the code box again');
    { const k = r.root.querySelector('#ss-sure'), I = r.root.querySelector('[data-action="frImport"]');   // 0.8.8: an important save goes only after the tick
      if (k) { check(I.disabled, 'Real: Import waits for the tick'); k.checked = true; r.dispatch('change', k); } }
    r.click('[data-action="frImport"]'); await flush(); await flush();
    server.job = {...server.job,id:10,kind:'friend',status:'running',stage:'patching',error:null};
    await r.timeouts.pop().fn(); await flush();
    server.job = {...server.job,status:'done',stage:'ready_to_upload',friend:{from:'anna1',slot:'sdimg_SAVEDATASARC0002',backup:'x'}};
    server.readyToUpload = true; server.slots[2].modified = true;
    await r.timeouts.pop().fn(); await flush();
    check(!r.root.querySelector('.fr-page') && r.root.querySelector('.fr-arrived') && deep(r.root.querySelector('.fr-arrived')).includes('anna1') && r.root.querySelector('#deleted') && r.root.querySelector('[data-action="upload"]'),
      'Real: done -> the Upload screen, its top line says it is anna1’s save and that the old one is backed up');
  }
}
// Community saves (2026-12-05 Trial; the owner: "every user can share and every user can pick up saves", "a couple of
// clicks", "make it top tier"): its own glowing card under Save Doctor in every language and on every screen, the Get tab
// (tiles, search, sort, the open save, like, Get this save), the Share tab (pick, Save Doctor's check, title, share, done),
// the demo with no request, and the real transport (POST /api/comm_list, comm_card, comm_share, comm_get; "already
// shared" opens that save). Threads (the owner: "like discord thread style ... rate the saves like thumbs up or thumbs
// down, they can comment inside in the thread also who created the save will have a star OP next to his name ... as
// admin i can remove posts saves, remove thumbs up or down ..., remove comments of other people, ... hide it"): a save
// opens as its thread (post, thumbs, comments, write, delete own), the admin's tools (scene community_admin), and the
// real transport for them (comm_comments, comm_vote, comm_comment).
async function communityChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const h = createHarness(), D = h.sandbox.SaveDemo, EN = h.sandbox.UI_COPY.en;
  // 1. the card: its own, right under Save Doctor, on every screen, in every language; the page in the three scenes
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    h.language(lang); const T = h.sandbox.UI_COPY[lang];
    for (const sc of ['edit','connect','download','upload','history','doctor']) {
      h.scenario(sc);
      const card = h.root.querySelector('#nav-community'), side = h.root.querySelector('.sidebar');
      const at = side ? side.children.findIndex(c=>c.id === 'nav-community') : -1;
      check(card && card.attrs['data-action'] === 'openView' && card.attrs['data-view'] === 'community' && cls(card).includes('comm-card')
        && deep(card).includes(T.cmName) && deep(card).includes(T.cmTag) && !card.querySelector('.trial-chip')
        && at > 0 && side.children[at - 1].id === 'nav-doctor' && !card.closest('.nav-list'),
        `${lang}/${sc}: the Community saves card (Share and get saves, Trial) sits on its own under Save Doctor`);
    }
    check(lang === 'en' || ['cmName','cmTag','cmIntro','cmGet','cmShare','cmPrivacy','cmTrialNote','cmGetNote','cmUp','cmDown','cmRate','cmComments','cmCommentsN','cmWrite','cmSend','cmNoComments','cmDelComment','cmBackThreads','cmAdminTools','cmSetVotes','cmVotesSet','cmHideLater','cmPutBack'].every(k=>T[k] && T[k] !== EN[k]) && T.cmOP, `${lang}: Community copy translated`);
    for (const sc of ['community','community_item','community_share','community_admin']) {
      h.scenario(sc);
      check(h.root.querySelector('.cm-page') && h.root.querySelector('#screen-title') && !h.root.innerHTML.includes('undefined') && cls(h.root.querySelector('#nav-community')).includes('active'),
        `${lang}/${sc}: the Community page (card lit)`);
    }
  }
  h.language('en');
  const before = h.fetches.length;
  // 2. Get: tiles, the open save, like, search, sort, Get this save (the demo swaps, as Save Swap does)
  h.scenario('community'); await flush();
  check(h.root.querySelectorAll('.cm-tile').length === 6 && h.root.querySelectorAll('.cm-ring').length === 6, 'Get: six demo saves, each with its progress ring');
  check(deep(h.root.querySelector('.cm-tile')).includes('Lucia 100% + every car') && h.root.querySelector('.cm-tile .cm-checked'), 'Get: a tile shows title and "Checked with Save Doctor"');
  { const tile = h.root.querySelector('.cm-tile');
    check(tile.querySelector('.cm-op') && deep(tile).includes('ViceKing') && deep(tile.querySelector('.cm-stats')).includes('96') && deep(tile.querySelector('.cm-stats')).includes('4'),
      'Get: a thread card shows who shared it (star OP), thumbs and comments'); }
  h.click('[data-action="cmOpen"][data-id="c0ffee000001"]'); await flush(); await flush();
  const det = h.root.querySelector('.cm-thread');
  check(det && !h.root.querySelector('.cm-grid') && !h.root.querySelector('#cm-q') && det.querySelector('[data-action="cmClose"]'), 'Get: a save opens as its thread (the list hidden, Back to threads)');
  // 0.5.6, the owner: "when i press back in the community save it get me the console download, should get me back where i was"
  check(h.root.querySelector('.toolbar [data-action="cmClose"]') && !h.root.querySelector('[data-action="closeView"]'),
    'Thread: the top Back goes back to the list, not out of Community');
  check(det.querySelector('.cm-post .cm-op') && deep(det.querySelector('.cm-post-h')).includes('ViceKing') && deep(det.querySelector('.cm-post')).includes('Have fun!'), 'Thread: the post, the sharer\'s name with the star OP, the text');
  check(det && deep(det).includes(EN.cmInside) && det.querySelectorAll('.cm-row').length >= 5 && deep(det).includes('950,000,000'), 'Get: the open save says what is inside (money, garage, Lucia, Jason, progress, mission)');
  check(det.querySelectorAll('.cm-slot').length >= 1 && det.querySelector('[data-action="cmGet"]') && !det.querySelector('[data-action="cmGet"]').disabled, 'Get: pick a slot, then Get this save');
  check(det.querySelector('[data-action="cmReport"]') && !det.querySelector('[data-action="cmDelete"]') && !det.querySelector('[data-action="cmModerate"]') && !det.querySelector('.cm-admin') && !det.querySelector('.cm-cmt-x'),
    'Get: someone else\'s save: Report, no Delete, no Hide, no admin tools, no deleting others\' comments');
  { const cmts = h.root.querySelectorAll('.cm-thread .cm-cmt'), op = cmts.filter(c=>cls(c).includes('op'));
    check(cmts.length === 4 && op.length === 1 && deep(op[0]).includes('ViceKing') && op[0].querySelector('.cm-op') && cmts[3].querySelector('.cm-adm') && deep(h.root.querySelector('#cm-c-h')).includes('4'),
      'Thread: the comments, the sharer\'s with the star OP, the admin\'s marked Admin, the count'); }
  const vote = v => h.root.querySelector(`[data-action="cmVote"][data-v="${v}"]`);
  check(vote('up').attrs['aria-pressed'] === 'true' && vote('down').attrs['aria-pressed'] === 'false' && deep(vote('up')).includes('96') && deep(vote('down')).includes('3'), 'Thread: thumbs up 96 (mine lit), thumbs down 3');
  h.click('[data-action="cmVote"][data-v="up"]'); await flush(); await flush();
  check(vote('up').attrs['aria-pressed'] === 'false' && deep(vote('up')).includes('95') && deep(vote('down')).includes('3'), 'Thread: a second click takes my thumb back at once');
  h.click('[data-action="cmVote"][data-v="down"]'); await flush(); await flush();
  check(vote('down').attrs['aria-pressed'] === 'true' && vote('up').attrs['aria-pressed'] === 'false' && deep(vote('down')).includes('4') && deep(vote('up')).includes('95'), 'Thread: thumbs down counts at once');
  h.click('[data-action="cmVote"][data-v="up"]'); await flush(); await flush();
  check(vote('up').attrs['aria-pressed'] === 'true' && vote('down').attrs['aria-pressed'] === 'false' && deep(vote('up')).includes('96') && deep(vote('down')).includes('3'), 'Thread: thumbs up moves the vote from down');
  h.click('[data-action="cmReport"]');
  check(h.root.querySelectorAll('[data-action="cmReportSend"]').length === 3, 'Get: Report asks why (fake, broken, bad)');
  h.click('[data-action="cmReport"]');
  check(h.root.querySelector('[data-action="cmSend"]').disabled, 'Thread: Send waits for text');
  { const ta = h.root.querySelector('#cm-cmt'); ta.value = 'Thanks, works great'; h.dispatch('input', ta); }
  check(!h.root.querySelector('[data-action="cmSend"]').disabled, 'Thread: with text Send can go');
  h.click('[data-action="cmSend"]'); await flush(); await flush();
  { const cmts = h.root.querySelectorAll('.cm-thread .cm-cmt'), mine = cmts.at(-1);
    check(cmts.length === 5 && deep(mine).includes('Thanks, works great') && deep(mine).includes('Player') && !cls(mine).includes('op') && mine.querySelector('[data-action="cmCmtDel"][data-n="901"]')
      && h.root.querySelectorAll('.cm-cmt-x').length === 1 && deep(h.root.querySelector('#cm-c-h')).includes('5') && deep(h.root.querySelector('.cm-ccount')).includes('5') && h.root.querySelector('[data-action="cmSend"]').disabled,
      'Thread: Send adds my comment (count 5, only mine can be deleted, the box empty)'); }
  h.click('[data-action="cmCmtDel"][data-n="901"]');
  check(h.root.querySelector('[data-action="cmCmtDelYes"][data-n="901"]') && h.root.querySelector('[data-action="cmCmtDelNo"]'), 'Thread: deleting my comment asks once more');
  h.click('[data-action="cmCmtDelNo"]');
  check(!h.root.querySelector('[data-action="cmCmtDelYes"]') && h.root.querySelectorAll('.cm-thread .cm-cmt').length === 5, 'Thread: Cancel keeps it');
  h.click('[data-action="cmCmtDel"][data-n="901"]'); h.click('[data-action="cmCmtDelYes"]'); await flush(); await flush();
  check(h.root.querySelectorAll('.cm-thread .cm-cmt').length === 4 && !deep(h.root.querySelector('.cm-thread')).includes('Thanks, works great') && deep(h.root.querySelector('#cm-c-h')).includes('4'), 'Thread: my comment is gone (count 4)');
  h.click('[data-action="cmGet"]'); await flush();
  check(h.root.querySelectorAll('.toast').length >= 1, 'Get this save: the demo swaps it in and says so');
  h.scenario('community'); await flush();
  h.click('[data-action="cmOpen"][data-id="c0ffee000002"]'); await flush(); await flush();
  check(h.root.querySelector('.cm-thread [data-action="cmDelete"]') && !h.root.querySelector('.cm-thread [data-action="cmReport"]') && !h.root.querySelector('.cm-admin'), 'Get: my own save: Delete, no Report, no admin tools');
  { const cmts = h.root.querySelectorAll('.cm-thread .cm-cmt');
    check(cmts.length === 2 && cls(cmts[1]).includes('op') && cmts[1].querySelector('.cm-op') && h.root.querySelectorAll('.cm-cmt-x').length === 1 && cmts[1].querySelector('.cm-cmt-x'),
      'Thread: in my own thread my comment has the star OP; only it can be deleted'); }
  h.click('.cm-thread [data-action="cmDelete"]');
  check(h.root.querySelector('[data-action="cmDeleteYes"]') && h.root.querySelector('[data-action="cmDeleteNo"]'), 'Get: Delete asks once more');
  h.click('[data-action="cmDeleteNo"]');
  check(!h.root.querySelector('[data-action="cmDeleteYes"]') && h.root.querySelector('.cm-thread'), 'Get: Cancel keeps the save');
  h.click('.cm-thread [data-action="cmClose"]');
  check(!h.root.querySelector('.cm-thread') && h.root.querySelectorAll('.cm-tile').length === 6 && h.root.querySelector('#cm-q'), 'Get: Back to threads shows the list again');
  check(h.root.querySelector('.toolbar [data-action="closeView"]') && !h.root.querySelector('[data-action="cmClose"]'), 'Get: on the list the top Back leaves Community again');
  h.click('[data-action="cmOpen"][data-id="c0ffee000001"]'); await flush(); await flush();
  h.click('.toolbar [data-action="cmClose"]'); await flush();
  check(!h.root.querySelector('.cm-thread') && h.root.querySelectorAll('.cm-tile').length === 6 && h.root.querySelector('.cm-tabs'), 'Thread: the top Back shows the list again (still in Community)');
  { const q = h.root.querySelector('#cm-q'); q.value = 'gold'; h.dispatch('change', q); await flush(); await flush(); }
  check(h.root.querySelectorAll('.cm-tile').length === 1 && deep(h.root.querySelector('.cm-tile')).includes('camo'), 'Get: search finds by title and tags');
  { const q = h.root.querySelector('#cm-q'); q.value = 'nothing like this'; h.dispatch('change', q); await flush(); await flush(); }
  check(h.root.querySelector('.cm-empty') && deep(h.root.querySelector('.cm-empty')).includes(EN.cmNoHit), 'Get: no hit says so');
  { const q = h.root.querySelector('#cm-q'); q.value = ''; h.dispatch('change', q); await flush(); await flush(); }
  h.click('[data-action="cmSort"][data-k="mine"]'); await flush(); await flush();
  check(h.root.querySelectorAll('.cm-tile').length === 1 && h.root.querySelector('.cm-mine'), 'Get: My saves shows only mine');
  h.click('[data-action="cmSort"][data-k="top"]'); await flush(); await flush();
  check(h.root.querySelectorAll('.cm-tile').length === 6 && h.root.querySelector('[data-action="cmSort"][data-k="top"]').attrs['aria-pressed'] === 'true', 'Get: Most downloaded sorts');
  // 2b. the admin (scene community_admin, the owner's "as admin i can ..."): the tools in the thread
  h.scenario('community_admin'); await flush(); await flush();
  { const adm = h.root.querySelector('.cm-admin');
    check(h.root.querySelector('.cm-thread') && adm && deep(adm).includes(EN.cmAdminTools) && h.root.querySelector('#cm-vu')?.value === '96' && h.root.querySelector('#cm-vd')?.value === '3'
      && adm.querySelector('[data-action="cmVotes"]') && adm.querySelector('[data-action="cmModerate"][data-act="hide"]') && adm.querySelector('[data-action="cmDelete"]'),
      'Admin: the thread has Admin tools (set thumbs, Hide for later, Delete)');
    check(!h.root.querySelector('.cm-post [data-action="cmDelete"]') && h.root.querySelectorAll('.cm-cmt-x').length === 4, 'Admin: Delete sits in the admin tools; every comment can be deleted');
    check(deep(adm).includes('96') && deep(adm).includes('3'), 'Admin: the real thumbs are shown'); }
  { const u = h.root.querySelector('#cm-vu'), d = h.root.querySelector('#cm-vd'); u.value = '5000'; h.dispatch('input', u); d.value = '0'; h.dispatch('input', d); }
  h.click('[data-action="cmVotes"]'); await flush(); await flush();
  check(deep(vote('up')).includes('5,000') && deep(vote('down')).includes('0') && !deep(vote('down')).includes('3') && h.root.querySelector('#cm-vu').value === '5000'
    && h.root.querySelectorAll('.toast').some(x=>deep(x).includes(EN.cmVotesSet)), 'Admin: thumbs set to any number (5,000 up, 0 down)');
  { const u = h.root.querySelector('#cm-vu'); u.value = '-1'; h.dispatch('input', u); }
  h.click('[data-action="cmVotes"]'); await flush(); await flush();
  check(deep(vote('up')).includes('5,000') && h.root.querySelectorAll('.toast').some(x=>cls(x).includes('error')), 'Admin: a number under 0 is refused');
  h.click('[data-action="cmModerate"][data-act="hide"]'); await flush(); await flush();
  check(h.root.querySelector('[data-action="cmModerate"][data-act="show"]') && h.root.querySelector('.cm-hidnote'), 'Admin: Hide for later hides it (Put back offered)');
  h.click('[data-action="cmModerate"][data-act="show"]'); await flush(); await flush();
  check(h.root.querySelector('[data-action="cmModerate"][data-act="hide"]') && !h.root.querySelector('.cm-hidnote'), 'Admin: Put back shows it again');
  h.click('[data-action="cmCmtDel"][data-n="11"]');
  check(h.root.querySelector('[data-action="cmCmtDelYes"][data-n="11"]'), 'Admin: deleting someone else\'s comment asks once more');
  h.click('[data-action="cmCmtDelYes"]'); await flush(); await flush();
  check(h.root.querySelectorAll('.cm-thread .cm-cmt').length === 3 && !deep(h.root.querySelector('.cm-thread')).includes('Works perfectly'), 'Admin: someone else\'s comment is gone');
  h.click('.cm-admin [data-action="cmDelete"]');
  check(h.root.querySelector('.cm-admin [data-action="cmDeleteYes"]') && h.root.querySelector('.cm-admin [data-action="cmDeleteNo"]'), 'Admin: Delete asks once more, right in the admin tools');
  h.click('.cm-admin [data-action="cmDeleteYes"]'); await flush(); await flush();
  check(!h.root.querySelector('.cm-thread') && h.root.querySelectorAll('.cm-tile').length === 5 && !h.root.querySelector('[data-action="cmOpen"][data-id="c0ffee000001"]'), 'Admin: the deleted save leaves the list');
  { const hid = h.root.querySelector('[data-action="cmOpen"][data-id="c0ffee000005"]');
    check(hid && cls(hid).includes('hidden') && hid.querySelector('.cm-hidtag'), 'Admin: a hidden save still shows to the admin, marked Hidden'); }
  // 3. Share: the Save Swap list (no Community saves in it), the card with Save Doctor's check, tags, share, done
  h.scenario('community_share'); await flush(); await flush();
  // 0.7.5 (owner: "only ... by the user account like we choose"): the account in use (Player) + the picked one, not Friend_99's others
  // 2026-12-08 (owner: "why all these saves ... browse from folder or download the save from his ps5! and then it shows"): two
  // big choices; only the picked save shows, the older ones (the account in use only) fold behind "Older saves"
  check(h.root.querySelector('.cm-choose [data-action="cmBrowse"]') && h.root.querySelector('.cm-choose [data-action="cmDownload"]'), 'Share: two big choices, Browse a folder and Download from my PS5');
  check(h.root.querySelectorAll('.cm-src').length === 1 && h.root.querySelector('.cm-src[aria-checked="true"][data-id="demo-swap-1"]') && h.root.querySelector('[data-action="cmOlder"]'), 'Share: only the picked save shows, the others fold away');
  h.click('[data-action="cmOlder"]'); await flush();
  check(h.root.querySelectorAll('.cm-src').length === 2 && h.root.querySelector('.cm-src[data-id="demo-swap-3"]') && !h.root.querySelector('.cm-src[data-id="demo-swap-2"]'), 'Share: Older saves: only the account in use (and the picked save)');
  check(cls(h.root.querySelector('.cm-doc')).includes('bad') && h.root.querySelector('#cm-fix')?.attrs.checked !== undefined, 'Share: Save Doctor\'s check, Fix ticked (optional)');
  check(h.root.querySelectorAll('.cm-doc-list li').length > 0 && deep(h.root.querySelector('.cm-doc')).includes(EN.cmDocOwn), 'Share: names the problems and says only the shared copy is fixed');
  check(deep(h.root.querySelector('.cm-privacy')).includes(EN.cmPrivacy), 'Share: says only the game file goes');
  check(h.root.querySelectorAll('[data-action="cmTagPick"]').length === 7 && h.root.querySelectorAll('[data-action="cmTagPick"][aria-pressed="true"]').length === 2, 'Share: tags');
  check(h.root.querySelector('label[for="cm-photo"]') && deep(h.root.querySelector('.cm-phs')).includes(EN.cmAddPhoto), 'Share: Add photos (up to 4)');
  { const t = h.root.querySelector('#cm-title'); t.value = 'ab'; h.dispatch('input', t); }
  check(h.root.querySelector('[data-action="cmShare"]').disabled, 'Share: a title under 3 letters cannot be shared');
  { const t = h.root.querySelector('#cm-title'); t.value = 'Lucia 100% + every car'; h.dispatch('input', t); }
  check(!h.root.querySelector('[data-action="cmShare"]').disabled, 'Share: with a title it can');
  h.click('[data-action="cmShare"]'); await flush(); await flush();
  check(h.root.querySelector('.cm-done') && h.root.querySelector('[data-action="cmSeeIt"]'), 'Share: done, with See it');
  h.click('[data-action="cmSeeIt"]'); await flush(); await flush();
  check(h.root.querySelector('[data-action="cmSort"][data-k="mine"]').attrs['aria-pressed'] === 'true', 'Share: See it opens My saves');
  check(h.fetches.length === before, 'Community demo: no request at all');
  // 4. the real transport
  { const sent = [], r = createHarness(false); await flush();
    const server = r.sandbox.SaveDemo.create('edit').state;
    let shareAnswer = null, voteAnswer = null;
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') {
        const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        const a = url.replace('/api/','');
        if (a === 'comm_list') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.community('comm_list', body)))};
        if (a === 'swap_sources') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.swapSources()))};
        if (a === 'comm_card') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.community('comm_card', body)))};
        if (a === 'comm_share') return shareAnswer || {ok:true,json:async()=>({id:'c0ffee0000ff',checked:true})};
        if (a === 'comm_get') return {ok:true,json:async()=>({job:3})};
        if (a === 'comm_vote' && voteAnswer) return voteAnswer;
        if (['comm_comments','comm_vote','comm_comment'].includes(a)) return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.community(a, body)))};
        return {ok:true,json:async()=>({ok:true})};
      }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    await r.timeouts.pop().fn(); await flush();
    r.click('#nav-community'); await flush(); await flush();
    const l = sent.filter(p=>p.url === '/api/comm_list');
    check(l.length === 1 && JSON.stringify(l[0].body) === JSON.stringify({sort:'new',q:'',offset:0}), 'Real: opening posts /api/comm_list {sort, q, offset} once');
    check(r.root.querySelectorAll('.cm-tile').length === 6, 'Real: the list shows');
    r.click('[data-action="cmOpen"][data-id="c0ffee000001"]'); await flush(); await flush();
    const cc = sent.filter(p=>p.url === '/api/comm_comments');
    check(cc.length === 1 && JSON.stringify(cc[0].body) === JSON.stringify({id:'c0ffee000001',offset:0}) && r.root.querySelectorAll('.cm-thread .cm-cmt').length === 4, 'Real: opening a save posts /api/comm_comments {id, offset} once and shows the thread');
    r.click('[data-action="cmVote"][data-v="down"]'); await flush(); await flush();
    const vv = sent.filter(p=>p.url === '/api/comm_vote');
    check(vv.length === 1 && JSON.stringify(vv[0].body) === JSON.stringify({id:'c0ffee000001',vote:'down'}) && r.root.querySelector('[data-action="cmVote"][data-v="down"]').attrs['aria-pressed'] === 'true'
      && deep(r.root.querySelector('[data-action="cmVote"][data-v="down"]')).includes('4'), 'Real: thumbs down posts /api/comm_vote {id, vote} and shows the count the server gives');
    voteAnswer = {ok:false,status:429,json:async()=>({error:'comm_slow',detail:'too fast'})};
    r.click('[data-action="cmVote"][data-v="up"]'); await flush(); await flush(); await flush();
    { const up = r.root.querySelector('[data-action="cmVote"][data-v="up"]'), dn = r.root.querySelector('[data-action="cmVote"][data-v="down"]');
      check(sent.filter(p=>p.url === '/api/comm_vote').length === 2 && JSON.stringify(sent.filter(p=>p.url === '/api/comm_vote')[1].body) === JSON.stringify({id:'c0ffee000001',vote:'up'})
        && dn.attrs['aria-pressed'] === 'true' && deep(dn).includes('4') && up.attrs['aria-pressed'] === 'false' && deep(up).includes('95')
        && r.root.querySelectorAll('.toast').some(x=>cls(x).includes('error')), 'Real: if the server says no, the thumbs go back and it says so'); }
    voteAnswer = null;
    { const ta = r.root.querySelector('#cm-cmt'); ta.value = '  Hi there  '; r.dispatch('input', ta); }
    r.click('[data-action="cmSend"]'); await flush(); await flush();
    const cs = sent.filter(p=>p.url === '/api/comm_comment');
    check(cs.length === 1 && JSON.stringify(cs[0].body) === JSON.stringify({id:'c0ffee000001',body:'Hi there'}) && r.root.querySelectorAll('.cm-thread .cm-cmt').length === 5, 'Real: Send posts /api/comm_comment {id, body} and shows it');
    // 0.8.8: both saves here look important (one played last, one furthest), so nothing goes before the tick
    { const G = r.root.querySelector('[data-action="cmGet"]'); check(G.disabled, 'Real: Get waits for the tick'); if (!G.disabled) r.click('[data-action="cmGet"]'); await flush();
      check(!sent.some(p=>p.url === '/api/comm_get'), 'Real: nothing is sent before the tick'); const k = r.root.querySelector('#ss-sure'); k.checked = true; r.dispatch('change', k); }
    r.click('[data-action="cmGet"]'); await flush(); await flush();
    const g = sent.filter(p=>p.url === '/api/comm_get');
    check(g.length === 1 && server.slots.some(s=>s.file === g[0].body.slot) && Object.keys(g[0].body.item).sort().join() === 'id,info,sha256,size,title'
      && g[0].body.item.sha256 === 'a'.repeat(64) && g[0].body.item.size === 2565888, 'Real: Get posts /api/comm_get {item: id, sha256, size, title, info; slot}');
    check(!r.root.querySelector('.cm-page'), 'Real: Get shows the task while it runs');
    const r2 = createHarness(false); await flush();
    r2.sandbox.fetch = r.sandbox.fetch;
    await r2.timeouts.pop().fn(); await flush();
    r2.click('#nav-community'); await flush(); await flush();
    r2.click('[data-action="cmTab"][data-k="share"]'); await flush(); await flush();
    check(sent.some(p=>p.url === '/api/swap_sources'), 'Real: Share reads the Save Swap list');
    // 0.6.2 (owner: "why there is no browse folder"): share a save from a folder, ZIP or file on this PC
    check(r2.root.querySelector('.cm-choose [data-action="cmBrowse"]') && !r2.root.querySelector('[data-action="cmBrowse"]').disabled, 'Real: Share a save offers Browse… for a folder, ZIP or file');
    r2.click('[data-action="cmBrowse"]'); await flush(); await flush();
    check(sent.some(p=>p.url === '/api/pick_folder') && !sent.some(p=>p.url === '/api/swap_folder'), 'Real: Browse… opens the engine’s folder dialog (/api/pick_folder); no folder chosen, nothing added');
    r2.click('[data-action="cmOlder"]'); await flush();
    r2.click('[data-action="cmSource"][data-id="demo-swap-3"]'); await flush(); await flush();
    const c = sent.filter(p=>p.url === '/api/comm_card');
    check(c.length === 1 && JSON.stringify(c[0].body) === JSON.stringify({source:'demo-swap-3'}), 'Real: picking a save posts /api/comm_card {source}');
    { const t = r2.root.querySelector('#cm-title'); t.value = '  My save  '; r2.dispatch('input', t); }
    r2.click('[data-action="cmTagPick"][data-k="cars"]');
    r2.click('[data-action="cmShare"]'); await flush(); await flush();
    const sh = sent.filter(p=>p.url === '/api/comm_share');
    check(sh.length === 1 && Object.keys(sh[0].body).sort().join() === 'body,fix,photos,source,tags,title' && sh[0].body.title === 'My save' && sh[0].body.source === 'demo-swap-3'
      && sh[0].body.fix === true && JSON.stringify(sh[0].body.tags) === '["cars"]' && Array.isArray(sh[0].body.photos), 'Real: Share posts /api/comm_share {source, title, body, tags, fix, photos}');
    check(r2.root.querySelector('.cm-done'), 'Real: then done');
    // "already shared": the engine's 409 names that save; the page opens it
    r2.click('[data-action="cmShareAgain"]');
    r2.click('[data-action="cmSource"][data-id="demo-swap-3"]'); await flush(); await flush();
    { const t = r2.root.querySelector('#cm-title'); t.value = 'Again'; r2.dispatch('input', t); }
    shareAnswer = {ok:false,status:409,json:async()=>({error:'comm_already',detail:'c0ffee000001'})};
    r2.click('[data-action="cmShare"]'); await flush(); await flush(); await flush();
    check(r2.root.querySelector('.cm-thread') && deep(r2.root.querySelector('#cm-d-title')).includes('Lucia 100%'), 'Real: "already shared" opens that save');
    check(!sent.some(p=>!['/api/comm_list','/api/comm_get','/api/swap_sources','/api/comm_card','/api/comm_share','/api/comm_comments','/api/comm_vote','/api/comm_comment','/api/pick_folder'].includes(p.url)), 'Real: Community sends nothing else (0.6.2: + the folder dialog of Browse…)'); }
  // 4c. 2026-12-08 owner: "when i click this save, and press ok, in the saves i dont see it ... should straight away show":
  // Browse -> OK -> the folder job runs (the folder row says it is unlocking) -> done: that save is picked, glows, "Just added"
  { const sent = [], r = createHarness(false); await flush();
    let server = r.sandbox.SaveDemo.create('edit').state, added = false;
    const NEW = {id:'new-folder-1',title:'PPSA01547',region:'NA / EU',user:'Folder: sdimg_SAVEDATASARC0001',subtitle:'The End of the Road',file:'SARC0001',where:'folder',saved:1795700000,progress:100,gameSaved:1795690000};
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') {
        const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        const a = url.replace('/api/','');
        if (a === 'comm_list') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.community('comm_list', body)))};
        if (a === 'swap_sources') { const d = JSON.parse(JSON.stringify(D.swapSources())); if (added) d.items.push(NEW); return {ok:true,json:async()=>d}; }
        if (a === 'comm_card') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.community('comm_card', body)))};
        if (a === 'pick_folder') return {ok:true,json:async()=>({path:'C:/Users/P/Documents/999 finshed/sdimg_SAVEDATASARC0001'})};
        if (a === 'swap_folder') { server = {...server, job:{...server.job, id:41, kind:'swap_folder', status:'running', stage:'swap_folder', log:[]}}; return {ok:true,json:async()=>({job:41})}; }
        return {ok:true,json:async()=>({ok:true})};
      }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    await r.timeouts.pop().fn(); await flush();
    r.click('#nav-community'); await flush(); await flush();
    r.click('[data-action="cmTab"][data-k="share"]'); await flush(); await flush();
    r.click('[data-action="cmBrowse"]'); await flush(); await flush(); await flush();
    const sf = sent.filter(p=>p.url === '/api/swap_folder');
    check(sf.length === 1 && /sdimg_SAVEDATASARC0001$/.test(sf[0].body.path), 'Share a save, Browse OK: the picked file is unlocked (/api/swap_folder)');
    await r.timeouts.pop().fn(); await flush();
    check(!r.root.querySelector('.cm-page') && /Please wait/.test(deep(r.root)), 'Browse OK: while it unlocks, the task screen shows (Please wait)');
    added = true; server = {...server, job:{...server.job, status:'done'}};
    await r.timeouts.pop().fn(); await flush(); await flush(); await flush();
    const tile = r.root.querySelectorAll('.cm-src').find(x=>x.attrs['data-id'] === 'new-folder-1');
    check(!!r.root.querySelector('.cm-page') && r.root.querySelector('[data-action="cmTab"][data-k="share"]')?.attrs['aria-selected'] === 'true', 'Browse OK, done: back on Share a save');
    check(tile && cls(tile).includes('glow') && cls(tile).includes('on') && /Just added/.test(deep(tile)), 'Browse OK, done: that save is picked, glows and says Just added');
    check(r.root.querySelector('.cm-fresh .cm-src') === tile && /From sdimg_SAVEDATASARC0001/.test(deep(r.root.querySelector('.cm-fresh'))) && r.root.querySelectorAll('.cm-src').length === 1, 'Browse OK, done: only that save shows, under From <its folder>');
    check(sent.filter(p=>p.url === '/api/comm_card').some(p=>p.body.source === 'new-folder-1'), 'Browse OK, done: its check starts at once (/api/comm_card)');
    r.click('[data-action="cmOlder"]'); await flush();
    r.dispatch('click', r.root.querySelectorAll('.cm-src').find(x=>x.attrs['data-id'] === 'demo-swap-3')); await flush(); await flush();
    check(!r.root.querySelectorAll('.cm-src').some(x=>cls(x).includes('glow')), 'Picking another save: the glow goes');
    // Download from my PS5: the download runs, then it comes back to Share a save (not the editor), that download's saves on top
    const DL = [{id:'dl-a',title:'PPSA01547',region:'NA / EU',user:'Player',subtitle:'The End of the Road',file:'SARC0001',where:'20261208-150000',saved:1795800000,progress:100},
                {id:'dl-b',title:'PPSA01547',region:'NA / EU',user:'Player',subtitle:'(Autosave) The End of the Road',file:'memory.dat',where:'20261208-150000',saved:1795800000,progress:100}];
    const fetch0 = r.sandbox.fetch; let dlDone = false;
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST' && url === '/api/download') { sent.push({url, body:{}}); server = {...server, job:{...server.job, id:42, kind:'download', status:'running', stage:'connecting', log:[]}}; return {ok:true,json:async()=>({job:42})}; }
      if (options.method === 'POST' && url === '/api/swap_sources' && dlDone) { sent.push({url, body:{}}); const d = JSON.parse(JSON.stringify(D.swapSources())); d.items.push(NEW, ...DL); return {ok:true,json:async()=>d}; }
      return fetch0(url, options);
    };
    r.click('[data-action="cmDownload"]'); await flush(); await flush();
    check(sent.some(p=>p.url === '/api/download'), 'Download from my PS5: starts the PS5 download');
    await r.timeouts.pop().fn(); await flush();
    check(!r.root.querySelector('.cm-page'), 'Download from my PS5: the download screen shows while it runs');
    dlDone = true; server = {...server, hasSession:true, job:{...server.job, status:'done', stage:'ready'}};
    await r.timeouts.pop().fn(); await flush(); await flush(); await flush();
    const fr = r.root.querySelector('.cm-fresh');
    check(!!r.root.querySelector('.cm-page') && r.root.querySelector('[data-action="cmTab"][data-k="share"]')?.attrs['aria-selected'] === 'true', 'Download done: back on Share a save, not the editor');
    check(fr && /From your PS5 download/.test(deep(fr)) && fr.querySelectorAll('.cm-src').map(x=>x.attrs['data-id']).sort().join() === 'dl-a,dl-b', 'Download done: that download’s saves show on top, nothing else');
    r.dispatch('click', fr.querySelectorAll('.cm-src')[0]); await flush(); await flush();
    check(sent.filter(p=>p.url === '/api/comm_card').some(p=>p.body.source === 'dl-a' || p.body.source === 'dl-b'), 'Download done: tapping one checks it for sharing');
    // 2026-12-08 (owner: "make it clickable this GTA VI Save Editor"): Astra XO's tile sends {axo:'home'}: the main screen again
    const home = data => (r.winListeners.message || []).forEach(fn=>fn({source:r.sandbox.parent, data}));
    r.sandbox.parent = {}; home({axo:'nope'}); await flush();
    check(!!r.root.querySelector('.cm-page'), 'Astra XO home: another message changes nothing');
    r.sandbox.parent = r.sandbox; home({axo:'home'}); await flush();
    check(!!r.root.querySelector('.cm-page'), 'Astra XO home: only from the Astra XO window around it (not a page of its own)');
    const outer = {}; r.sandbox.parent = outer; (r.winListeners.message || []).forEach(fn=>fn({source:{}, data:{axo:'home'}})); await flush();
    check(!!r.root.querySelector('.cm-page'), 'Astra XO home: not from another window');
    home({axo:'home'}); await flush();
    check(!r.root.querySelector('.cm-page') && !!r.root.querySelector('#screen-title'), 'Astra XO home: the GTA VI Save Editor tile brings the editor back to its main screen'); }
  // 4b. 2026-12-06, the free GTA app (the owner: "Yes, add it", "Instant"): the sign-in shows only when Community opens
  { const sent = [], r = createHarness(false); await flush();
    const server = {...r.sandbox.SaveDemo.create('edit').state, commLogin:true, commUser:null};
    let signinAnswer = null;
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') {
        const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        const a = url.replace('/api/','');
        if (a === 'comm_signin') return signinAnswer || {ok:true,json:async()=>({name:body.username.toLowerCase(),made:body.create === true})};
        if (a === 'comm_list') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.community('comm_list', body)))};
        return {ok:true,json:async()=>({ok:true})};
      }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    await r.timeouts.pop().fn(); await flush();
    check(r.root.querySelector('#nav-community') && !r.root.querySelector('#cm-user') && !sent.some(p=>p.url.startsWith('/api/comm_')), 'Free app: the Community card shows, no sign-in and no Community request before it is opened');
    r.click('#nav-community'); await flush(); await flush();
    const pw = r.root.querySelector('#cm-pw');
    check(r.root.querySelector('.cm-login') && r.root.querySelector('#cm-user') && pw && pw.attrs.type === 'password' && pw.attrs.autocomplete === 'current-password' && !r.root.querySelector('.cm-grid'),
      'Free app: opening Community shows the sign-in (username, password), not the list');
    check(!sent.some(p=>p.url === '/api/comm_list'), 'Free app: no list request before signing in');
    { const u = r.root.querySelector('#cm-user'); u.value = 'Lucia'; r.dispatch('input', u); const p = r.root.querySelector('#cm-pw'); p.value = 'secret-pass-1'; r.dispatch('input', p); }
    signinAnswer = {ok:false,status:401,json:async()=>({error:'comm_login_bad',detail:'Wrong username or password.'})};
    r.click('[data-action="cmLoginGo"]'); await flush(); await flush();
    check(deep(r.root.querySelector('.cm-login [role="alert"]')).includes(EN.errors.comm_login_bad) && r.root.querySelector('#cm-user'), 'Free app: a wrong password shows its message and keeps the form');
    check(!r.root.innerHTML.includes('secret-pass-1'), 'Free app: the password is never written into the page');
    signinAnswer = null;
    r.dispatch('keydown', r.root.querySelector('#cm-pw'), {key:'Enter'}); await flush(); await flush(); await flush();
    const si = sent.filter(p=>p.url === '/api/comm_signin');
    check(si.length === 2 && JSON.stringify(si[1].body) === JSON.stringify({username:'Lucia',password:'secret-pass-1',create:false}), 'Free app: Enter signs in with /api/comm_signin {username, password, create:false}');
    check(r.root.querySelectorAll('.cm-tile').length === 6 && !r.root.querySelector('.cm-login') && deep(r.root.querySelector('.cm-me')).includes('lucia'), 'Free app: signed in, the list shows with "Signed in as"');
    r.click('[data-action="cmSignOut"]'); await flush(); await flush();
    check(sent.some(p=>p.url === '/api/comm_signout') && r.root.querySelector('.cm-login') && !r.root.querySelector('.cm-tile'), 'Free app: Sign out shows the sign-in again');
    r.click('[data-action="cmLoginMode"][data-k="make"]'); await flush();
    check(r.root.querySelector('#cm-pw').attrs.autocomplete === 'new-password' && deep(r.root.querySelector('[data-action="cmLoginGo"]')).includes(EN.cmLoginMakeGo), 'Free app: New account switches the form');
    { const u = r.root.querySelector('#cm-user'); u.value = 'newbie'; r.dispatch('input', u); const p = r.root.querySelector('#cm-pw'); p.value = 'another-pass-2'; r.dispatch('input', p); }
    r.click('[data-action="cmLoginGo"]'); await flush(); await flush(); await flush();
    const mk = sent.filter(p=>p.url === '/api/comm_signin').pop();
    check(mk.body.create === true && mk.body.username === 'newbie' && r.root.querySelectorAll('.cm-tile').length === 6, 'Free app: New account posts create:true and opens the list at once');
    check(!sent.some(p=>!['/api/comm_signin','/api/comm_signout','/api/comm_list'].includes(p.url)), 'Free app: the sign-in sends nothing else'); }
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) { const T = h.sandbox.UI_COPY[lang];
    check(['cmLoginT','cmLoginD','cmLoginIn','cmLoginMake','cmLoginUser','cmLoginPw','cmLoginPwNew','cmLoginGo','cmLoginMakeGo','cmLoginBusy','cmLoginPrivacy','cmSignedAs','cmSignOut','cmLoginMade'].every(k=>T[k] && (lang === 'en' || T[k] !== EN[k] || k === 'cmLoginGo' && T[k] === T.cmLoginIn))
      && ['comm_login','comm_login_missing','comm_login_bad','comm_login_wait','comm_login_name','comm_login_password','comm_login_taken','comm_login_many'].every(k=>T.errors[k] && (lang === 'en' || T.errors[k] !== EN.errors[k])),
      `${lang}: the Community sign-in is translated`); }
  { const h2 = createHarness(); h2.scenario('community'); await flush();
    check(!h2.root.querySelector('.cm-login') && !h2.root.querySelector('.cm-me'), 'Astra XO builds: no sign-in and no Sign out (the loader signs in)'); }
  // 5. pictures only through picBox: shared photos /pic/k/, drafts /pic/d/; the engine serves both
  const app = fs.readFileSync(path.join(here,'app.js'),'utf8'), eng = fs.readFileSync(path.join(here,'..','engine','app.py'),'utf8');
  check(/kind === 'k' \|\| kind === 'd' \? 'c1' : catVersion\(\)/.test(app) && app.includes("picBox('k',{pic:`${it.id}_0`") && app.includes("picBox('d',{pic:p"), 'picBox shows Community photos (/pic/k/<id>_<n>, drafts /pic/d/<stem>) without the catalog');
  check(eng.includes("/pic/k/([0-9a-f]{12})_([0-3])\\.webp") && eng.includes("/pic/d/([0-9a-f]{16})\\.webp"), 'the engine serves /pic/k/ (shared) and /pic/d/ (drafts) only by strict names');
  console.log('PASS: Community saves (own glowing card in 10 languages, Get: thread cards, search, sort, the thread: post, star OP, thumbs up / down, comments, write, delete own, report, delete, Get this save; Admin: set thumbs, hide / put back, delete any comment, delete the save; Share: pick, check, tags, title, done; no request in the demo; real transport).');
}
async function roundThreeChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const h = createHarness();
  const languages = Object.keys(h.sandbox.UI_LANGUAGES);
  const flatten = (value,prefix = '') => Object.entries(value).flatMap(([key,v]) =>
    typeof v === 'object' ? flatten(v,prefix+key+'.') : [[prefix+key,v]]);
  const baseKeys = flatten(h.sandbox.UI_COPY.en).map(([k])=>k).sort();
  const chinesePhrases = [...flatten(h.sandbox.UI_COPY.zh),...flatten(h.sandbox.UI_COPY['zh-TW'])]
    .flatMap(([,v])=>v.match(/[\p{Script=Han}]{6,}/gu) || []);
  check(languages.length === 10,'Exactly ten supported languages');
  check(h.doc.getElementById('language').value === 'en','Fresh visit uses English even with Chinese browser locale');
  for (const lang of languages) {
    const entries = flatten(h.sandbox.UI_COPY[lang]);
    assert.deepEqual(entries.map(([k])=>k).sort(),baseKeys,`${lang}: exact key coverage`);
    for (const [key,value] of entries) {
      check(typeof value === 'string' && value.trim().length > 0,`${lang}/${key}: nonempty translation`);
      if (!['zh','zh-TW','ja'].includes(lang)) check(!/\p{Script=Han}/u.test(value),`${lang}/${key}: no Chinese text`);
      if (lang === 'ja') check(!chinesePhrases.some(p=>value.includes(p)),`${lang}/${key}: no copied Chinese prose (Japanese kanji allowed)`);
    }
    h.language(lang);
    for (const scene of h.sandbox.SaveDemo.scenarios) {
      h.scenario(scene.id);
      for (const el of h.root.querySelectorAll('*')) {
        // Language autonyms and game-provided titles intentionally stay verbatim.
        if (el.closest('#language') || el.matches('.slot-title')) continue;
        if (!['zh','zh-TW','ja'].includes(lang)) check(!/\p{Script=Han}/u.test(el.textContent),`${lang}/${scene.id}: rendered copy has no Chinese`);
        if (lang === 'ja') check(!chinesePhrases.some(p=>el.textContent.includes(p)),`${lang}/${scene.id}: no Chinese prose`);
      }
      // 0.5.1: New features starts closed; its cards are checked open too, so these checks still cover them
      if (h.root.querySelector('[data-action="trialZone"][aria-expanded="false"]')) {
        h.click('[data-action="trialZone"]');
        for (const el of h.doc.getElementById('tz-body').querySelectorAll('*')) {
          if (!['zh','zh-TW','ja'].includes(lang)) check(!/\p{Script=Han}/u.test(el.textContent),`${lang}/${scene.id}: rendered copy has no Chinese (New features)`);
          if (lang === 'ja') check(!chinesePhrases.some(p=>el.textContent.includes(p)),`${lang}/${scene.id}: no Chinese prose (New features)`);
        }
        h.click('[data-action="trialZone"]');
      }
      const footer = h.root.querySelector('.edition');
      check(footer.querySelector('.mono').textContent === '0.1.0-demo',`${lang}/${scene.id}: version from state`);
      check(h.doc.title.includes(h.sandbox.UI_COPY[lang].subtitle),`${lang}: localized document title`);
      if (scene.id === 'edit') {
        check(h.root.querySelector('.slot-title').textContent === h.sandbox.SaveDemo.create('edit').state.slots[0].subtitle,`${lang}: game subtitle unchanged`);
        check(h.root.querySelector('[data-money]').value === '5,000',`${lang}: English thousands separator`);
      }
      if (scene.id === 'offline' || scene.id === 'quit_done') check(!h.root.querySelector('.running'),`${lang}/${scene.id}: no endless spinner`);
    }
    h.scenario('edit');
    let confirmations = 0;
    h.sandbox.confirm = message=>{check(message === h.sandbox.UI_COPY[lang].quitConfirm,`${lang}: localized confirmation`); confirmations++; return false;};
    h.click('[data-action="quit"]'); await flush();
    check(confirmations === 1 && h.root.querySelector('[data-action="maxEverything"]'),`${lang}: cancel keeps app running`);
    h.sandbox.confirm = ()=>true;
    h.scenario('transferring'); h.click('[data-action="quit"]'); await flush();
    check(h.root.innerHTML.includes(h.sandbox.UI_COPY[lang].quitBusy),`${lang}: simulated busy response`);
    h.scenario('edit'); h.click('[data-action="quit"]'); await flush();
    check(h.root.innerHTML.includes(h.sandbox.UI_COPY[lang].quitDone),`${lang}: simulated exit`);
    check(h.fetches.length === 0,`${lang}: all scenes and quit have zero network requests`);
    const reopened = createHarness(true,h.storage);
    check(reopened.doc.getElementById('language').value === lang,`${lang}: preference survives reopening`);
  }
  const invalid = createHarness(true,new Map([['gta6-save-editor.language','not-a-language']]));
  check(invalid.doc.getElementById('language').value === 'en','Invalid stored language falls back to English');
  const unavailable = {get(){throw new Error('Storage denied');},set(){throw new Error('Storage denied');}};
  const privateMode = createHarness(true,unavailable); privateMode.language('fr');
  check(privateMode.doc.getElementById('language').value === 'fr','Storage failure does not break language switching');
  const failed = createHarness(false,new Map(),true); await flush();
  await failed.timeouts.pop().fn(); await failed.timeouts.pop().fn();
  check(failed.root.innerHTML.includes(failed.sandbox.UI_COPY.en.offline) && !failed.root.querySelector('.running'),'Initial consecutive failures replace loading screen');
  const real = createHarness(false); await flush();
  const requests = [];
  real.sandbox.fetch = async(url,options={})=>{
    requests.push({url,options});
    return {ok:false,status:409,json:async()=>({error:'busy'})};
  };
  real.sandbox.confirm = ()=>false; real.click('[data-action="quit"]'); await flush();
  check(requests.length === 0,'Declined confirmation never reaches transport');
  real.sandbox.confirm = ()=>true; real.click('[data-action="quit"]'); await flush();
  check(requests.length === 1 && requests[0].url === '/api/quit' && requests[0].options.method === 'POST','Quit uses documented POST endpoint (in memory only)');
  check(requests[0].options.headers['Content-Type'] === 'application/json','Quit sends JSON Content-Type');
  check(real.root.innerHTML.includes(real.sandbox.UI_COPY.en.quitBusy),'HTTP 409 busy has specific quit message');
  real.sandbox.fetch = async()=>{throw new Error('Simulated lost response');};
  real.click('[data-action="quit"]'); await flush();
  check(real.root.innerHTML.includes(real.sandbox.UI_COPY.en.quitFailed) && !real.root.querySelector('[data-action="quit"]').disabled,'Failed quit is retryable and never claims success');
  let finishQuit;
  real.sandbox.fetch = (url,options)=>{requests.push({url,options});return new Promise(resolve=>{finishQuit=resolve;});};
  real.click('[data-action="quit"]'); real.click('[data-action="quit"]');
  check(requests.length === 2,'Double click sends only one quit request');
  finishQuit({ok:true,status:204,json:async()=>{throw new Error('No JSON on 204');}}); await flush();
  check(real.root.innerHTML.includes(real.sandbox.UI_COPY.en.quitDone),'Successful empty response shows exited page');
  await real.timeouts.pop().fn();
  check(requests.length === 2 && real.timeouts.length === 0,'Successful quit stops all future state polling');
  const race = createHarness(false); await flush();
  let finishRead;
  race.sandbox.fetch = (url,options={})=> options.method === 'POST'
    ? Promise.resolve({ok:true,status:200})
    : new Promise(resolve=>{finishRead=resolve;});
  const stalePoll = race.timeouts.pop().fn();
  race.click('[data-action="quit"]'); await flush();
  finishRead({ok:true,json:async()=>race.sandbox.SaveDemo.create('need_power').state});
  await stalePoll;
  check(race.root.innerHTML.includes(race.sandbox.UI_COPY.en.quitDone) && !race.root.querySelector('.power-layout'),'Late state response cannot reopen the app after quit');
  check(race.timeouts.length === 0,'Late poll cannot restart polling after quit');
}
// 2026-12-10 Completion tab (Trial; Save Garage's, by NotHGM): every button sends exactly Save Garage's choice object
async function completionChecks() {
  const flush = async () => { for (let i = 0; i < 4; i++) await new Promise(resolve=>setImmediate(resolve)); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const J = JSON.stringify, marks = s => (s.match(/\{\w+\}/g) || []).sort().join();
  { // the texts: all languages, same marks; the engine's names too
    const h = createHarness(), C = h.sandbox.UI_COPY, keys = Object.keys(C.en).filter(k=>/^cx[A-Z]/.test(k)), D = h.sandbox.SaveDemo.completion();
    const used = [...new Set([...fs.readFileSync(path.join(here,'completion.js'),'utf8').matchAll(/'(cx[A-Z]\w*)'/g)].map(m=>m[1]))].filter(k=>!/^cx(Fold|Retry|Filter|CheatF|Cat|Line|StuntUndo|Stunt|Add|RobUndo|ActUndo|Act|SrAll|SrNone|CollUndo|CheatsUndo|Cheats|UndoPart|Repair|RepairUndo)$/.test(k));
    check(keys.length > 250 && used.filter(k=>!/^cx(E_|Ep_|H_|S_|K_?|T_|M_)$/.test(k)).every(k=>C.en[k]), 'Completion: every text the tab asks for exists (missing: ' + used.filter(k=>!C.en[k]).join() + ')');
    for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
      const T = C[lang], same = keys.filter(k=>T[k] === C.en[k]);
      check(keys.every(k=>T[k] && marks(T[k]) === marks(C.en[k])) && T.errors.completion_refused && (lang === 'en' || (same.length < 14 && same.every(k=>C.en[k].length < 14) && T.errors.completion_refused !== C.en.errors.completion_refused)), `${lang}: Completion texts translated, with the same {marks}`);
      if (lang !== 'en') check(D.cheats.cheats.every(c=>h.sandbox.UI_CX_DATA[lang][c.effect] && h.sandbox.UI_CX_DATA[lang][c.condition]), `${lang}: every cheat's effect and condition is translated`);
      check(!/customer/i.test(keys.map(k=>T[k]).join(' ')), `${lang}: no "customer"`);
      // the whole tab drawn with everything open
      h.language(lang); h.scenario('edit'); await flush(); h.click('[data-action="edCat"][data-cat="completion"]'); await flush();
      for (let i = 0; i < 3; i++) for (const k of h.root.querySelectorAll('[data-action="cxFold"]').filter(b=>b.attrs['aria-expanded'] === 'false').map(b=>b.attrs['data-k'])) h.click(`[data-action="cxFold"][data-k="${k}"]`);
      check(h.root.querySelectorAll('.cx-fold').length === 16 && h.root.querySelectorAll('.cx-cheat').length === 62 && h.root.querySelectorAll('.cx-line').length === 35 && !/undefined|\[object|NaN|\{\w+\}/.test(deep(h.root.querySelector('#completion'))), `${lang}: the Completion tab drawn with every part open`);
    }
  }
  const server = createHarness().sandbox.SaveDemo, st = server.create('edit').state, sent = [];
  let data = server.completion(), refuse = null, again = server.completionAgain();
  const h = createHarness(false); await flush();
  h.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
      if (url === '/api/completion_again' && !again) return {ok:false,status:500,json:async()=>({error:'internal'})};
      return {ok:true,json:async()=>JSON.parse(J(url === '/api/completion' ? data : url === '/api/completion_again' ? again : url === '/api/completion_preview' ? refuse || server.completionPreview(body.pick) : url === '/api/patch' ? {job:1} : {}))}; }
    return {ok:true,json:async()=>JSON.parse(J(st))}; };
  await h.timeouts.pop().fn(); await flush();
  const Q = s=>h.root.querySelector(s), QA = s=>h.root.querySelectorAll(s), of = url=>sent.filter(s=>s.url === url);
  const press = async id => { const b = Q('#' + id); check(b && b.attrs.disabled === undefined, `Completion: ${id} can be pressed`); h.dispatch('click', b); await flush(); };
  const tick = async (id, on, value) => { const b = Q('#' + id); if (on !== undefined) b.checked = on; if (value !== undefined) b.value = value; h.dispatch('change', b); await flush(); };
  const last = () => of('/api/completion_preview').at(-1)?.body.pick;
  const gives = (want, what) => check(J(last()) === J(want), `Completion: ${what} (${J(last())})`);
  const clear = async () => { await press('cx-clear'); check(!Q('#cx-clear') && deep(Q('.cx-state')).includes('Nothing picked yet'), 'Completion: Clear picks clears'); };
  check(!of('/api/completion').length, 'Completion: nothing is read before the tab is opened');
  h.click('[data-action="edCat"][data-cat="completion"]'); await flush();
  check(of('/api/completion').length === 1 && of('/api/completion_again').length === 1 && J(of('/api/completion')[0].body) === J({slot:of('/api/completion')[0].body.slot}), 'Completion: opened, the save is read once, then Apply again is asked');
  check(Q('.cx-credit').querySelector('.trial-chip') && !deep(Q('.cx-credit')).includes('NotHGM'), 'Completion: Trial; the credit is in About and on GitHub (the owner, 2026-12-10)');
  check(Q('#cat-completion').querySelector('.trial-chip') && h.root.querySelectorAll('.ecat-tile .trial-chip').length === 1 && deep(Q('#cat-completion').querySelector('.ecat-name')).trim() === 'Completion', 'Completion: its category tile says Trial, beside the name (2026-12-11; no other tile does)');
  check(QA('.cx-card').length === 5 && QA('.cx-fold').length === 16 && !QA('.cx-cheat').length && !QA('.cx-line').length && deep(Q('.cx-num')).includes('27.52%'), 'Completion: five checklist cards, 16 closed parts, the 100% figure');
  for (const k of ['cat-story','cat-crime','cat-collect','cat-acts','cat-disc','missedEvents','cheats','stunts','compendium','discovery','challenges','gyms','activities','robberies','fencing','activities2','hoops','vehicles','collectibles','tasks','gangs','courses','flamingos']) h.click(`[data-action="cxFold"][data-k="${k}"]`);
  await flush();
  for (const k of ['story','optionaltasks','gangs','waink','underwater','kenton','flamingos_or_playlists_1','flamingos_or_playlists_2']) check(Q(`[data-cx-line="${k}"]`) && !Q(`#cx-b-line-${k}`) && Q(`[data-cx-line="${k}"]`).querySelector('.cx-why'), `Completion: ${k} is read only, with a reason`);
  // one line each
  const LINE = {bankjobs:{robberies:{lines:['bankjobs'],vaults:'large'}}, vaults:{robberies:{lines:['vaults'],vaults:'large'}}, narcotics:{fencing:{lines:['narcotics'],character:'lucia'}}, vehiclesfenced:{fencing:{lines:['vehicles'],character:'lucia'}},
    cardsets:{collectibles:{categories:['cards'],card_items:'skip',watch_items:'skip'}}, magazines:{collectibles:{categories:['magazines'],card_items:'skip',watch_items:'skip'}}, styles:{collectibles:{categories:['watches'],card_items:'skip',watch_items:'skip'}},
    meditation:{activities:{spots:'all',character:'lucia'}}, hoops:{hoops:{hoops:'all',scored:true,county_counters:'update'}}, vehicles:{vehicles:{count:'min'}}, challenges:{challenges:{categories:'all'}},
    animals:{compendium:{groups:['animals']}}, weapons:{compendium:{groups:['weapons']}}, stunts:{stunts:{groups:['jumps','base','bridges']}},
    races:{activities2:{lines:['races'],level:{races:'full'},unverified_ok:false}}, racechallenges:{activities2:{lines:['racechallenges'],level:{racechallenges:'counter'},unverified_ok:false}}, shootingranges:{activities2:{lines:['shootingranges'],level:{shootingranges:'full'},unverified_ok:false}},
    videogames:{activities2:{lines:['videogames'],level:{videogames:'full'},unverified_ok:false}}, minigolf:{activities2:{lines:['minigolf'],level:{minigolf:'counter'},unverified_ok:false}}, drones:{activities2:{lines:['drones'],level:{drones:'full'},unverified_ok:false}},
    bret:{activities2:{lines:['bret'],level:{bret:'counter'},unverified_ok:true}}, pool:{activities2:{lines:['pool'],level:{pool:'full'},unverified_ok:true}}};
  check(deep(Q('[data-cx-line="pool"]')).includes('Done, can be updated') && deep(Q('#cx-b-line-pool')).includes('Apply again') && deep(Q('[data-cx-line="bret"]')).includes('Experimental'), 'Completion: a finished line the pick would still change offers Apply again; Bret is marked experimental');
  for (const [k, want] of Object.entries(LINE)) {
    await press('cx-b-line-' + k); gives(want, `the ${k} line`);
    check(Q(`[data-cx-line="${k}"]`).attrs.class.includes('on') && deep(Q(`[data-cx-line="${k}"]`).querySelector('.cx-v')).includes('→') === (k !== 'pool'), `Completion: ${k} shows Picked and its new value`);
    await press('cx-b-line-' + k); check(!Q('#cx-clear'), `Completion: Undo on ${k}`);
  }
  // the parts
  const PART = [['cx-b-stunt-jumps',{stunts:{groups:['jumps']}}],['cx-b-stunt-all',{stunts:{groups:['jumps','base','bridges']}}],['cx-b-comp-animals',{compendium:{groups:['animals']}}],['cx-b-discovery',{discovery:{categories:'all'}}],
    ['cx-b-chal-all',{challenges:{categories:'all'}}],['cx-b-gyms',{gyms:{gyms:'all'}}],['cx-b-activities',{activities:{spots:'all',character:'lucia'}}],['cx-b-robberies-convenience',{robberies:{lines:['convenience'],vaults:'large'}}],
    ['cx-b-robberies-all',{robberies:{lines:['bankjobs','paydayloans','smashngrabs','stickups','vaults','convenience','liquor'],vaults:'large'}}],['cx-b-fencing-all',{fencing:{lines:data.fencing.lines.map(l=>l.key),character:'lucia'}}],
    ['cx-b-act-vc',{activities2:{lines:['vc'],level:{vc:'full'},unverified_ok:true}}],['cx-b-hoops',{hoops:{hoops:'all',scored:true,county_counters:'update'}}],['cx-b-vehicles',{vehicles:{count:'min'}}],['cx-b-vehicles-all',{vehicles:{count:'all'}}],
    ['cx-b-act-all',{activities2:{lines:['videogames','races','racechallenges','shootingranges','minigolf','drones'],level:{videogames:'full',races:'full',racechallenges:'counter',shootingranges:'full',minigolf:'counter',drones:'full'},unverified_ok:false}}],
    ['cx-b-coll-flamingos',{collectibles:{categories:['flamingos'],card_items:'skip',watch_items:'skip',experimental:['flamingos']}}],['cx-b-coll-bookswaps',{collectibles:{categories:['bookswaps'],card_items:'skip',watch_items:'skip',experimental:['bookswaps']}}]];
  for (const [id, want] of PART) { await press(id); gives(want, id); await clear(); }
  // challenges one by one, and one taken back from all
  const chal = data.challenges.categories.map(c=>c.key);
  await press('cx-b-chal-' + chal[0]); await press('cx-b-chal-' + chal[1]); gives({challenges:{categories:chal.slice(0, 2)}}, 'two challenge kinds');
  await press('cx-b-chal-all'); await press('cx-b-chal-' + chal[2]); gives({challenges:{categories:chal.filter(k=>k !== chal[2])}}, 'every challenge kind but one'); await clear();
  // the cards' pocket
  await press('cx-b-coll-cards'); await tick('cx-give', true); gives({collectibles:{categories:['cards'],card_items:'give',watch_items:'skip',card_character:'jason'}}, 'cards into the pocket of the character played last');
  check(deep(h.doc.getElementById('review-list')).includes('Whose pocket: Jason'), 'Completion: the Review says whose pocket gets the cards (2026-12-11: a note in the code had cut it out)');
  await tick('cx-who', undefined, 'lucia'); gives({collectibles:{categories:['cards'],card_items:'give',watch_items:'skip',card_character:'lucia'}}, 'cards into Lucia’s pocket');
  check(deep(h.doc.getElementById('review-list')).includes('Whose pocket: Lucia'), 'Completion: the Review follows the pocket picked');
  await tick('cx-give', false); await clear();
  // shooting range courses
  const ids = data.activities2.lines.find(l=>l.key === 'shootingranges').items.map(i=>i.id), box = id => 'cx-sr-' + id.replace('/', '-');
  check(QA('.cx-course').length === 42 && Q('#' + box(ids[0])).attrs.disabled !== undefined && Q('#' + box(ids[0])).checked, 'Completion: 42 courses; a gold one is ticked and locked');
  await tick(box(ids[2]), true); await tick(box(ids[1]), true); gives({activities2:{lines:['shootingranges'],level:{shootingranges:'full'},unverified_ok:false,courses:[ids[1],ids[2]]}}, 'two courses');
  await press('cx-sr-all'); gives({activities2:{lines:['shootingranges'],level:{shootingranges:'full'},unverified_ok:false}}, 'every course');
  await tick(box(ids[5]), false); check(last().activities2.courses.length === 40 && !last().activities2.courses.includes(ids[5]), 'Completion: one course taken out of all'); await press('cx-sr-none'); check(!Q('#cx-clear'), 'Completion: no course, nothing picked');
  // cheats and their story option, missed events
  check(deep(Q('#cx-b-cheats')).includes('Unlock all 62 cheats') && QA('.cx-cheat').length === 62 && !Q('#cx-cheats').querySelectorAll('[data-action]').length && deep(Q('#cx-p-cheats')).includes('turns off trophies and saving'), 'Completion: 62 cheats, one button for all, and the warning');
  await tick('cx-flag', true); gives({cheats:{cheats:[],story_flag:true}}, 'the story option alone');
  await press('cx-b-cheats'); gives({cheats:{cheats:'all',story_flag:true}}, 'all cheats with the story option');
  await press('cx-b-cheats'); gives({cheats:{cheats:[],story_flag:true}}, 'cheats taken back, the option kept');
  await press('cx-b-cheats'); await tick('cx-flag', false); gives({cheats:{cheats:'all'}}, 'all cheats'); await clear();
  h.click('[data-action="cxCheatF"][data-v="open"]'); await flush(); check(QA('.cx-cheat').length === 1, 'Completion: the Unlocked filter'); h.click('[data-action="cxCheatF"][data-v=""]'); await flush();
  { const q = Q('#cx-cheat-q'); q.value = '$250,000'; h.dispatch('input', q); check(QA('.cx-cheat').length >= 1 && QA('.cx-cheat').length < 5, 'Completion: cheat search'); q.value = ''; h.dispatch('input', q); }
  await tick('cx-ev-collab1010', true); gives({missedEvents:{collab1010:'read'}}, 'the 1010 event, post read');
  await tick('cx-me-collab1010-delivered', true); gives({missedEvents:{collab1010:'delivered'}}, 'the 1010 event, delivered'); await clear();
  check(!Q('#cx-ev-noPawsClause') && !Q('#cx-ev-badDriver') && QA('.cx-event').length === 3, 'Completion: an event that was not missed has no switch');
  { const q = Q('#cx-fl-q'); check(Q('#cx-fl-rows').querySelectorAll('tr').length === 6, 'Completion: flamingo records listed'); q.value = '001b'; h.dispatch('input', q); check(Q('#cx-fl-rows').querySelectorAll('tr').length === 1 && !Q('#cx-fl-rows').querySelectorAll('[data-action]').length, 'Completion: flamingo search; nothing to press'); q.value = ''; h.dispatch('input', q);
    await tick('cx-fl-s', undefined, 'recorded_found'); check(Q('#cx-fl-rows').querySelectorAll('tr').length === 1, 'Completion: flamingo state filter'); await tick('cx-fl-s', undefined, ''); }
  // a category, and everything
  await press('cx-cat-disc'); gives({vehicles:{count:'min'},compendium:{groups:['weapons','animals']}}, 'the Discovery card'); await press('cx-cat-disc'); check(!Q('#cx-clear'), 'Completion: the card’s Undo');
  await press('cx-all');
  { const p = last(); check(J(Object.keys(p).sort()) === J(['activities','activities2','challenges','collectibles','compendium','discovery','fencing','gyms','hoops','robberies','stunts','vehicles']) && !p.activities2.lines.includes('bret') && !p.activities2.lines.includes('pool') && J(p.collectibles.categories) === J(['cards','magazines','watches']) && p.robberies.lines.includes('convenience') && !('experimental' in p.collectibles), 'Completion: Complete everything safe picks each part, no experiment, no cheat'); }
  check(Q('#cx-after').attrs.class.includes('on') && !deep(Q('#cx-after')).includes('27.52'), 'Completion: the figure after the picks');
  await tick('cx-exp', true); await press('cx-all');
  check(last().activities2.lines.includes('bret') && J(last().collectibles.experimental) === J(['bookswaps','magazinestyles','flamingos']), 'Completion: with experiments');
  { const r = deep(h.doc.getElementById('review-list'));
    check(['Book swaps (experimental)','Magazine styles (experimental)','Cocaine flamingos (experimental)'].every(s=>r.includes(s)) && /Bret[^,·]*\(Experimental\)/.test(r), 'Completion: Review marks every experimental pick (' + r.slice(0, 600) + ')'); }
  await tick('cx-exp', false);
  { const p = last(), c = p.collectibles || {}; check(!['bookswaps','magazinestyles','flamingos'].some(k=>(c.categories || []).includes(k)) && !('experimental' in c) && !('repair' in c) && !p.activities2.lines.includes('bret') && !p.activities2.unverified_ok
      && J(c.categories) === J(['cards','magazines','watches']), 'Completion: experiments off takes every experimental pick out (' + J(p) + ')'); }
  await clear();
  // 2026-12-11 his two undo repairs (Wyman's shells, hideout watches): with experiments only, a row each with the count
  if (!Q('#cx-p-collectibles')) h.click('[data-action="cxFold"][data-k="collectibles"]'), await flush();
  check(Q('#cx-p-collectibles') && !Q('#cx-b-rep-wyman_shells') && !Q('#cx-b-rep-hideout_watches'), 'Completion: the repairs are hidden while experiments are off');
  await tick('cx-exp', true);
  { const t = deep(Q('#cx-p-collectibles')); check(Q('#cx-b-rep-wyman_shells') && Q('#cx-b-rep-hideout_watches') && t.includes('Undo a sweep of Wyman’s shells') && t.includes('3 of the 15 shells are') && t.includes('Entries it puts back: 3')
      && t.includes('Kolt Bowling Alley') && t.includes('Entries it puts back: 1') && (t.match(/not tested on a PS5/gi) || []).length >= 2, 'Completion: both repairs shown, each with its count, what it does and that it is not tested on a PS5'); }
  await press('cx-b-rep-wyman_shells'); gives({collectibles:{categories:[],card_items:'skip',watch_items:'skip',experimental:['wymanshells'],repair:['wyman_shells']}}, 'the shells undo, with his experiment name');
  await press('cx-b-rep-hideout_watches'); gives({collectibles:{categories:[],card_items:'skip',watch_items:'skip',experimental:['wymanshells','hideoutwatches'],repair:['wyman_shells','hideout_watches']}}, 'both repairs');
  { const r = deep(h.doc.getElementById('review-list')); check(r.includes('Wyman’s shells marked found by a bulk edit') && r.includes('Hideout watches marked found by a bulk edit'), 'Completion: Review names both repairs'); }
  await press('cx-b-coll-magazines'); gives({collectibles:{categories:['magazines'],card_items:'skip',watch_items:'skip',experimental:['wymanshells','hideoutwatches'],repair:['wyman_shells','hideout_watches']}}, 'a category picked keeps the repairs');
  await press('cx-b-coll-magazines'); await press('cx-b-rep-wyman_shells'); gives({collectibles:{categories:[],card_items:'skip',watch_items:'skip',experimental:['hideoutwatches'],repair:['hideout_watches']}}, 'one repair undone');
  await tick('cx-exp', false); check(!Q('#cx-clear') && !Q('#cx-b-rep-hideout_watches'), 'Completion: experiments off takes the repair back');
  // Review, the count, Prepare; a feature card that does the same may go along
  await press('cx-b-cheats'); await press('cx-b-line-stunts'); const want = {cheats:{cheats:'all'},stunts:{groups:['jumps','base','bridges']}};
  const review = deep(h.doc.getElementById('review-list'));
  check(review.includes('Completion: Cheats') && review.includes('Completion: Stunts') && /\(trial\)/i.test(review) && deep(Q('#cat-completion')).includes('2'), 'Completion: Review lists the picks, the tile counts them');
  check(/Trial picks: 2\./.test(deep(h.doc.getElementById('review-list').querySelector('.basket-trial'))), 'Completion: the Review\'s Trial note counts the two picks (2026-12-11)');
  const card = Q('[data-feature="cheats"]'); check(card && card.attrs.disabled === undefined, 'Completion: this save also offers the Cheats card of Trophies & Map'); h.dispatch('click', card); await flush();
  h.click('[data-action="patch"]'); await flush();
  check(of('/api/patch').length === 1 && of('/api/patch')[0].body.changes.some(c=>c.kind === 'cheats' || c.src !== undefined) && J(of('/api/patch')[0].body.completion) === J(want), 'Completion: Prepare sends completion in /api/patch');
  h.click('[data-action="resetAll"]'); await flush(); check(!Q('#cx-clear') && of('/api/completion').length === 1, 'Completion: Undo all clears the picks, no second read');
  // refused preview
  refuse = {ok:false,code:'edit_failed',part:'stunts',name:'SaveError',detail:'demo reason'}; await press('cx-b-line-stunts');
  check(deep(Q('#cx-refused')).includes('Stunts') && deep(Q('#cx-refused')).includes('demo reason') && Q('#cx-b-undopart'), 'Completion: a refused part is named, with why and an Undo'); await press('cx-b-undopart'); check(!Q('#cx-refused') && !Q('#cx-clear'), 'Completion: that Undo takes the part back'); refuse = null;
  // Max everything leaves the tab alone
  h.click('[data-action="maxEverything"]'); await flush(); check(!Q('#cx-clear'), 'Completion: Max everything does not touch it');
  // another save: the picks go, that save is read; parts it can't read say so
  await press('cx-b-line-races'); data = {...server.completion(), robberies:null, cheats:null, errors:{robberies:'demo'}}; again = null;
  h.dispatch('click', Q('#dd-save')); await flush();
  const opt = QA('[data-action="pickSlot"]').find(b=>b.attrs['data-value'] !== of('/api/completion')[0].body.slot), other = opt?.attrs['data-value']; h.dispatch('click', opt); await flush();
  check(of('/api/completion').length === 2 && of('/api/completion').at(-1).body.slot === other && !Q('#cx-clear'), 'Completion: another save clears the picks and is read');
  check(deep(Q('#cx-missing')).includes('Robberies') && deep(Q('#cx-missing')).includes('Cheats') && deep(Q('#cx-p-robberies')).includes('can’t be read yet') && !Q('#cx-b-line-bankjobs') && Q('#cx-b-line-races') && !Q('#cx-b-line-pool') && !Q('#cx-b-act-pool'), 'Completion: a part that can’t be read says so, the rest works; no Apply again when it can’t be asked');
  await press('cx-all'); check(!('robberies' in last()), 'Completion: everything without the part that can’t be read');
  // 2026-12-11 (review 5): a missed event that can be offered again and is not tested on a PS5 is an experiment like the others:
  // the Review says so, and "Include experiments" off takes it out; a tested one (the 1010 event) stays and carries no mark
  { const base = server.completion();
    data = {...base, missedEvents:{...base.missedEvents, events:base.missedEvents.events.map(e=>e.key === 'noPawsClause' ? {...e, canReoffer:true, state:'missed'} : e)}}; again = server.completionAgain();
    h.dispatch('click', Q('#dd-save')); await flush();
    const now = of('/api/completion').at(-1).body.slot, opt = QA('[data-action="pickSlot"]').find(b=>b.attrs['data-value'] !== now); h.dispatch('click', opt); await flush();
    check(of('/api/completion').length === 3 && !Q('#cx-clear') && Q('#cx-ev-noPawsClause') && Q('#cx-ev-collab1010'), 'Completion: a save whose No Paws Clause was missed offers it again');
    const paws = () => h.root.querySelectorAll('.cx-event').find(a=>a.attrs['data-cx-event'] === 'noPawsClause');
    check(deep(paws()).includes('Experimental') && !Q('#cx-exp').checked, 'Completion: that event says Experimental on its card; the experiments box is off');
    await tick('cx-ev-noPawsClause', true); gives({missedEvents:{noPawsClause:true}}, 'the experimental event picked by hand, the box off');
    await tick('cx-ev-collab1010', true); gives({missedEvents:{noPawsClause:true,collab1010:'read'}}, 'both events');
    { const r = deep(h.doc.getElementById('review-list')); check(r.includes('No Paws Clause (Experimental)') && r.includes('1010 x Grotti Collab') && !r.includes('1010 x Grotti Collab (Experimental)'),
        'Completion: Review marks the experimental missed event, not the tested one (' + r.slice(0, 400) + ')'); }
    await tick('cx-exp', true); gives({missedEvents:{noPawsClause:true,collab1010:'read'}}, 'the box on leaves both events picked');
    await tick('cx-exp', false); gives({missedEvents:{collab1010:'read'}}, 'experiments off takes the experimental missed event out, the tested one stays');
    check(!Q('#cx-ev-noPawsClause').checked && Q('#cx-ev-collab1010').checked && !deep(h.doc.getElementById('review-list')).includes('No Paws Clause'), 'Completion: its switch is off again and the Review no longer names it');
    await tick('cx-ev-noPawsClause', true); await tick('cx-ev-collab1010', false); gives({missedEvents:{noPawsClause:true}}, 'the experimental event alone');
    await tick('cx-exp', true); await tick('cx-exp', false); check(!Q('#cx-clear') && !Q('#cx-ev-noPawsClause').checked, 'Completion: experiments off with only that event picked leaves nothing picked');
  }
}
main().catch(error=>{console.error(error);process.exitCode = 1;});

// Astra XO save limits: one save = one upload that carries an edit; the page shows what is left and blocks only paid uploads.
async function savesChecks() {
  const h = createHarness();
  const tick = () => { const c = h.doc.getElementById('deleted'); c.checked = true; h.dispatch('change',c); };
  const deep = el => el.textContent + el.children.map(deep).join(' ');
  const line = () => h.doc.getElementById('saves-line'), says = s => deep(line()).includes(s);
  h.scenario('edit'); check(!line(),'Saves line only on the upload page');
  h.scenario('upload'); check(line() && says('12 saves left') && line().getAttribute('role') === 'status','Upload page shows the saves left');
  check(says('uses 1 save'),'An edited upload says it uses one save');
  tick(); check(!h.root.querySelector('[data-action="upload"]').disabled,'Saves left: upload allowed');
  for (const id of ['saves_none','saves_off']) {
    h.scenario(id);
    check(line() && (line().attrs.class || '').includes('blocked') && line().getAttribute('role') === 'alert',`${id}: saves line warns`);
    check(says(id === 'saves_off' ? 'Off' : '0 saves left') && says('Ask the owner'),`${id}: says what to do`);
    tick(); check(h.root.querySelector('[data-action="upload"]').disabled,`${id}: an edited upload is blocked after the deletion tick`);
    h.root.querySelector('[data-action="upload"]').disabled = false; h.click('[data-action="upload"]');
    check(h.doc.getElementById('scenario').value === id,`${id}: the guard holds even when the button is forced on`);
  }
  h.scenario('saves_free'); check(line() && !(line().attrs.class || '').includes('blocked') && says('free'),'Restore upload is free even with no saves left');
  tick(); check(!h.root.querySelector('[data-action="upload"]').disabled,'Free upload allowed with no saves left');
  h.click('[data-action="upload"]'); check(h.doc.getElementById('scenario').value === 'preparing','Free upload starts');
  // The owner's own copy (build_kind OWNER_BUILD): limits is null, so no saves line, no saves_* text, Upload never blocked.
  const owner = h.sandbox.SaveDemo.create('no_limits').state;
  check(owner.limits === null && owner.host === 'astraxo' && owner.slots.some(s=>s.modified),'No limits: Astra XO state with limits null and an edited save');
  const savesText = () => Object.entries(h.sandbox.UI_COPY.en.errors).filter(([k])=>k.startsWith('saves_')).some(([,v])=>deep(h.root.querySelector('.main-card')).includes(v));   // the step card only: the demo picker lists every error text
  h.scenario('error:saves_none'); check(savesText(),'No limits: the saves_* text check sees an error page (control)');
  h.scenario('no_limits'); check(!line() && !h.root.querySelector('.saves-line') && !savesText(),'No limits: no saves line and no saves_* message');
  check(h.root.querySelector('[data-action="upload"]').disabled,'No limits: upload still waits for the deletion tick');
  tick(); check(!h.root.querySelector('[data-action="upload"]').disabled,'No limits: an edited upload is allowed');
  h.click('[data-action="upload"]'); check(h.doc.getElementById('scenario').value === 'preparing','No limits: the edited upload starts');
  // The same state as the engine sends it (real transport, in memory only): the upload is posted, nothing blocks it.
  const real = createHarness(false); await new Promise(resolve=>setImmediate(resolve));
  const posted = [];
  real.sandbox.fetch = async(url,options = {})=>{
    if (options.method === 'POST') posted.push(url);
    return {ok:true,json:async()=>(options.method === 'POST' ? {job:JSON.parse(JSON.stringify(owner.job))} : JSON.parse(JSON.stringify(owner)))};
  };
  await real.timeouts.pop().fn();
  { const c = real.doc.getElementById('deleted'); c.checked = true; real.dispatch('change',c); }
  check(!real.doc.getElementById('saves-line') && !real.root.querySelector('[data-action="upload"]').disabled,'No limits (engine state): no saves line, upload allowed');
  real.click('[data-action="upload"]'); await new Promise(resolve=>setImmediate(resolve));
  check(posted.length === 1 && posted[0] === '/api/upload','No limits (engine state): the edited upload is sent (memory only)');
  for (const [code,action] of [['saves_none','dismiss'],['saves_off','dismiss'],['saves_old_loader','dismiss'],['saves_signin','dismiss'],['saves_offline','upload'],['saves_bad_answer','upload'],['saves_not_ready','upload']]) {
    for (const lang of ['en','de','ja']) {
      h.language(lang); h.scenario('error:'+code);
      check(h.root.innerHTML.includes(h.sandbox.UI_COPY[lang].errors[code]),`${lang}/${code}: error text shown`);
      check(h.root.querySelector('[data-action="recover"]').dataset.recovery === action,`${lang}/${code}: recovery ${action}`);
    }
  }
  h.language('en');
  console.log('PASS: save limits (saves left, blocked paid uploads, free restore, no limits in the owner copy, saves_* errors and recovery).');
}

// New features: History / Health pages (mock fixtures, no requests), row Max/Reset, Undo all, review list, toasts, timeline.
async function premiumChecks() {
  for (const lang of ['en','zh','de','ja']) {
    const h = createHarness();
    h.language(lang);
    h.scenario('edit');
    const fetchesBefore = h.fetches.length;
    h.click('#nav-history');
    await new Promise(resolve=>setImmediate(resolve));
    check(h.root.querySelectorAll('.hist-item').length === 5,`${lang}: history lists five uploads`);   // 0.3.2: two lines as the user build writes them (paid, notOwn)
    check(h.root.querySelectorAll('.stat').length === 3,`${lang}: history shows three stat tiles`);
    check(h.root.querySelector('[data-action="closeView"]'),`${lang}: history has a back button`);
    h.click('[data-action="closeView"]');
    check(!h.root.querySelector('.hist-item') && h.root.querySelector('[data-money]'),`${lang}: back returns to the edit screen`);
    h.click('#nav-health');
    await new Promise(resolve=>setImmediate(resolve));
    check(h.root.querySelectorAll('.health-item').length === 8,`${lang}: health lists eight checks`);
    check(h.root.querySelector('.health-summary').attrs.class.includes('warn'),`${lang}: one warning makes a yellow summary`);
    check(h.root.querySelectorAll('.health-fix').length === 1,`${lang}: only the warning shows a fix`);
    check(h.fetches.length === fetchesBefore,`${lang}: tool pages make no requests in demo mode`);
    h.click('[data-action="closeView"]');

    // Row Max / Reset on the first money row (bank, 5,000 in the demo)
    const first = h.root.querySelector('[data-money]');
    const key = first.attrs['data-money'];
    h.click(`[data-action="rowMax"][data-key="${key}"]`);
    check(h.root.querySelector('[data-money]').value === '999,999,999',`${lang}: row Max fills the account maximum`);
    check(h.root.querySelector('.money-row').attrs.class.includes('changed'),`${lang}: changed row is highlighted`);
    check(h.doc.getElementById('review-list').children.length === 1,`${lang}: review lists the one change`);
    h.click(`[data-action="rowReset"][data-key="${key}"]`);
    check(h.root.querySelector('[data-money]').value === '5,000',`${lang}: row reset restores the current value`);

    // Max everything + Undo all + toast (0.8.5: no tiers)
    h.click('[data-action="maxEverything"]');
    check(h.root.querySelector('[data-money]').value === '999,999,999',`${lang}: Max everything brings BuckMe to its most`);
    check(h.root.querySelectorAll('.toast').length >= 1,`${lang}: Max everything shows a toast`);
    h.click('[data-action="resetAll"]');
    check(h.root.querySelector('[data-money]').value === '5,000' && h.root.querySelector('[data-action="patch"]').disabled,`${lang}: Undo all clears every change`);
    h.advance(4000);
    check(h.root.querySelectorAll('.toast').length === 0,`${lang}: toasts disappear after a few seconds`);

    // Live timeline while downloading
    h.scenario('downloading');
    check(h.root.querySelectorAll('.tl').length >= 4,`${lang}: download timeline lists its steps`);
    const tl = h.root.querySelectorAll('.tl').map(e=>e.attrs.class.split(/\s+/));
    check(tl.some(c=>c.includes('done')) && tl.filter(c=>c.includes('active')).length === 1,`${lang}: timeline marks done steps and exactly one current step`);
    check(h.doc.getElementById('elapsed').textContent === '1:15',`${lang}: elapsed time shown (demo task started 75 s ago)`);
  }
  console.log('PASS: history, health check, row Max/Reset, Undo all, review list, toasts and timeline.');
}

// Owner's requests (2026-12-01): step 3 is "Edit save" in every language (it edits packages and unlocks too), the PS5 power
// button is held about 1 second, and the PS5 Pro mode switch is gone (the engine finds a PS5 Pro by itself).
async function ownerChecks() {
  const h = createHarness();
  const app = fs.readFileSync(path.join(here,'app.js'),'utf8'), mock = fs.readFileSync(path.join(here,'mock.js'),'utf8');
  const oldSteps = ['Edit money','修改金额','修改金額','所持金の変更','금액 수정','Editar dinero','Editar dinheiro','Geld ändern','Modifier l’argent','Изменить деньги'];
  const oldTitles = ['Edit money','改金额','修改金額','所持金を変更','금액 수정','Editar dinero','Editar dinheiro','Geld ändern','Modifier l’argent','Изменить деньги'];
  check(h.sandbox.UI_COPY.en.steps[2] === 'Edit save' && h.sandbox.UI_COPY.en.editTitle === 'Edit save','Step 3 and the edit heading say Edit save');
  check(/pick a category/.test(h.sandbox.UI_COPY.en.editDesc) && !/package/i.test(h.sandbox.UI_COPY.en.editDesc),'0.8.5: the edit description says pick a category, no packages');
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    const T = h.sandbox.UI_COPY[lang];
    check(!oldSteps.includes(T.steps[2]) && !oldTitles.includes(T.editTitle),`${lang}: step 3 and the heading no longer say Edit money`);
    check(T.powerRelease.includes('1') && !/beep|piep|bip|сигнал|삐|ピッ|嗶|滴/i.test(T.powerRelease),`${lang}: power button held about 1 second, no beep`);
    h.language(lang); h.scenario('edit');
    check(h.doc.getElementById('screen-title').textContent === T.editTitle,`${lang}: edit heading`);
    check(h.root.querySelectorAll('.step-name')[2].textContent === T.steps[2],`${lang}: the rail names step 3`);
    h.scenario('need_power');
    check(h.root.querySelector('.power-copy h2').textContent === T.powerRelease,`${lang}: the power dialog says how long to hold`);
  }
  h.language('en'); h.scenario('need_power');
  check(h.root.querySelector('.coach-text p').textContent.includes('about 1 second, then let go'),'Power coach: hold about 1 second, then let go');
  check(!/beep/i.test(app) && !/Edit money/.test(app),'app.js: no beep, no Edit money');
  check(!/togglePro|ps5pro|ps5Pro|PS5 Pro mode/.test(app) && !/ps5Pro/.test(mock),'No PS5 Pro mode switch: the page never sends ps5pro');
  console.log('PASS: Edit save, power button held about 1 second, no PS5 Pro mode switch.');
}

// GarlicSaves key (0.3.2): a PC without its own key gets the key card first (A: log in through the browser, B: paste a key
// from the dashboard); Download and Start pairing wait for the key with the reason beside them; the card shows the code to
// approve and turns green by itself; the engine's 'no_key' (job error or HTTP 409) leads to the same card.
async function keyChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const h = createHarness();
  const card = () => h.root.querySelector('.key-card'), dl = () => h.root.querySelector('.main-card [data-action="download"]');
  check(h.sandbox.SaveDemo.errors.includes('no_key'),'Demo errors include no_key');
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    const T = h.sandbox.UI_COPY[lang];
    h.language(lang);
    // no key: one card above the step's card, both routes, Download off with the reason beside it
    h.scenario('login');
    const kids = h.root.querySelector('.content').children;
    check(cls(card()).includes('need') && h.root.querySelectorAll('.key-card').length === 1,`${lang}/login: one key card`);
    check(kids.indexOf(card()) >= 0 && kids.indexOf(card()) < kids.indexOf(h.root.querySelector('main')),`${lang}/login: the card sits above the step's card`);
    check(deep(card()).includes(T.keyTitle) && deep(card()).includes(T.keyIntro),`${lang}/login: what GarlicSaves is, once per PC`);
    const login = h.root.querySelector('.key-card [data-action="garlicLogin"]');
    check(login && !login.disabled && login.textContent === T.keyLogin && cls(login).includes('primary') && deep(card()).includes(T.keyRecommended),`${lang}/login: A, Log in to GarlicSaves (recommended)`);
    check(T.keyLoginSteps.length === 3 && h.root.querySelectorAll('.key-steps li').length === 3 && T.keyLoginSteps.every(s=>deep(card()).includes(s)),`${lang}/login: A's three steps (sign in, approve the code, the card turns green)`);
    check(h.root.querySelector('.key-card [data-action="garlicSite"]')?.textContent === T.keyDashboard && h.doc.getElementById('garlic-key-form') && h.doc.getElementById('garlic-key') && deep(card()).includes(T.keyHaveTitle),`${lang}/login: B, dashboard and paste box`);
    check(dl().disabled && dl().attrs['aria-describedby'] === 'key-first' && deep(h.doc.getElementById('key-first')).includes(T.keyFirst),`${lang}/login: Download waits for the key and says why`);
    check(deep(h.root.querySelector('.coach')).includes(T.keyFirst) && deep(h.root.querySelector('.sidebar')).includes(T.keyMissing),`${lang}/login: the HUD and the rail say no key yet`);
    dl().disabled = false; h.click('.main-card [data-action="download"]');
    check(h.doc.getElementById('scenario').value === 'login' && cls(card()).includes('need'),`${lang}/login: a forced Download does nothing without a key`);
    // A in the demo: the code waits for approval, then the card turns green by itself and Download is on
    h.click('.key-card [data-action="garlicLogin"]');
    check(cls(card()).includes('wait') && h.root.querySelector('.key-code')?.textContent === 'WDJB-MJHT' && deep(card()).includes(T.keyWaiting),`${lang}: A shows the code and waits`);
    check(!h.root.querySelector('[data-action="garlicLogin"]') && deep(h.root.querySelector('.coach')).includes(T.keyWaitTitle) && deep(h.root.querySelector('.sidebar')).includes(T.keyWaiting),`${lang}: waiting: one login only, the HUD and rail say so`);
    h.advance(6000);
    check(cls(card()).includes('ready') && deep(card()).includes(T.keyReady) && !dl().disabled && !h.doc.getElementById('key-first'),`${lang}: approved, the card turns green by itself and Download is on`);
    // B in the demo: a pasted key turns the card green
    h.scenario('login');
    { const input = h.doc.getElementById('garlic-key'); input.value = 'demo-worker-key-0123456789'; h.dispatch('input',input); h.dispatch('submit',h.doc.getElementById('garlic-key-form')); }
    check(cls(card()).includes('ready') && !dl().disabled,`${lang}: B, a saved key turns the card green`);
    // Connect on a first start: the card, and Search still works (finding the PS5 needs no key)
    h.scenario('key_connect');
    check(cls(card()).includes('need') && !h.root.querySelector('[data-action="discover"]').disabled,`${lang}/key_connect: card on Connect, Search stays on`);
    h.scenario('key_wait');
    check(cls(card()).includes('wait') && h.root.querySelector('.key-code').textContent === 'WDJB-MJHT' && dl().disabled && h.root.querySelector('.key-card [data-action="keyReopen"]'),`${lang}/key_wait: code, the page again, Download still waits`);
    h.scenario('key_error');
    check(cls(card()).includes('error') && deep(card()).includes(T.keyLoginFailed) && h.root.querySelector('.key-card [data-action="garlicLogin"]') && dl().disabled,`${lang}/key_error: the login did not finish, try again`);
    h.scenario('key_ready');
    check(cls(card()).includes('ready') && !dl().disabled && deep(h.root.querySelector('.sidebar')).includes(T.keyReady),`${lang}/key_ready: green strip, Download on`);
    // the engine's no_key: the key card is in the error card and its Log in to GarlicSaves is the recovery
    h.scenario('error:no_key');
    const rec = h.root.querySelector('[data-action="recover"]');
    check(h.root.querySelector('.card-head p').textContent === T.errors.no_key,`${lang}/no_key: error text`);
    check(h.root.querySelector('.main-card .key-card') && h.root.querySelectorAll('.key-card').length === 1 && !h.root.querySelector('[data-action="garlicLogin"]'),`${lang}/no_key: one key card, in the error card`);
    check(rec && rec.dataset.recovery === 'garlic_login' && rec.textContent === T.keyLogin && rec.closest('.key-card'),`${lang}/no_key: recovery is Log in to GarlicSaves`);
    h.click('[data-action="recover"]');
    check(!h.root.querySelector('.status-orb') && cls(card()).includes('wait'),`${lang}/no_key: the error steps aside and the card waits with the code`);
    h.scenario('error:key_rejected');
    check(h.root.querySelector('[data-action="recover"]').textContent === T.keyLogin,`${lang}/key_rejected: the login button in this language`);
    // 0.8.9, a PC that has a key: "Get a new key" in the left column; the old key stays until the new one is here
    h.scenario('download');
    const rail = () => deep(h.root.querySelector('.sidebar')), change = () => h.doc.getElementById('key-change');
    for (const k of ['keyOnPc','keyApproved','keyChange','keyChangeHint','keyNewTitle','keyNewIntro','keyKeepOld','keyNewDesc','keySameDesc']) check(typeof T[k] === 'string' && (lang === 'en' || T[k] !== h.sandbox.UI_COPY.en[k]),`${lang}/${k}: there, and translated`);
    check(change() && change().textContent === T.keyChange && !change().disabled && rail().includes(T.keyChangeHint) && !card(),`${lang}: with a key, Get a new key in the left column and no card`);
    h.click('#key-change');
    check(cls(card()).includes('wait') && deep(card()).includes(T.keyNewTitle) && deep(card()).includes(T.keyNewIntro) && !change() && !dl().disabled,`${lang}: the code card opens, the old key still works (Download stays on)`);
    h.click('[data-action="keyKeep"]');
    check(!card() && change() && rail().includes(T.keyReady),`${lang}: Keep my old key puts the card away`);
    h.click('#key-change'); h.advance(6000);
    check(cls(card()).includes('ready') && deep(card()).includes(T.keyNewDesc),`${lang}: approved, the card says the new key is in use`);
    h.scenario('login');
    check(!change(),`${lang}: without a key the left column has no Get a new key`);
  }
  h.language('en');
  check(h.fetches.length === 0,'Key card demo makes zero requests');
  // The real transport adapter against engine-shaped state (in memory only; no socket exists in this harness)
  const real = createHarness(false); await flush();
  const posts = [];
  let server = real.sandbox.SaveDemo.create('login').state;
  real.sandbox.fetch = async(url,options = {})=>{
    if (options.method === 'POST') {
      posts.push({url,body:JSON.parse(options.body || '{}')});
      if (url === '/api/garlic_login') server.garlic = {hasKey:false,login:{status:'pending',code:'QXZT-PLMB',url:'https://garlicsaves.com/device?user_code=QXZT-PLMB',error:null}};
      if (url === '/api/garlic_key') server.garlic = {hasKey:true,login:{status:'done',code:null,url:null,error:null}};
      if (url === '/api/garlic_site') return {ok:true,json:async()=>({url:'https://garlicsaves.com/dashboard'})};
      if (url === '/api/open_discord') return {ok:true,json:async()=>({ok:true})};
      if (url === '/api/upload') return {ok:false,status:409,json:async()=>({error:'no_key',detail:'No GarlicSaves key on this PC'})};
    }
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
  };
  const poll = () => real.timeouts.pop().fn();
  const rcard = () => real.root.querySelector('.key-card'), rdl = () => real.root.querySelector('.main-card [data-action="download"]');
  await poll();
  check(cls(rcard()).includes('need') && rdl().disabled,'Engine state without a key: the key card, Download off');
  rdl().disabled = false; real.click('.main-card [data-action="download"]'); await flush();
  check(posts.length === 0,'Without a key a forced Download sends nothing');
  real.click('.key-card [data-action="garlicSite"]'); await flush();
  check(posts.length === 1 && posts[0].url === '/api/garlic_site','B: Open my GarlicSaves dashboard posts /api/garlic_site (memory only)');
  real.click('#nav-discord'); await flush();
  check(posts.length === 2 && posts[1].url === '/api/open_discord' && Object.keys(posts[1].body).length === 0,'Tools > Join Discord posts /api/open_discord with no address in it (memory only)');
  posts.pop();
  { const input = real.doc.getElementById('garlic-key'); input.value = '  Ab3_def-0123456789xyz  '; real.dispatch('input',input); real.dispatch('submit',real.doc.getElementById('garlic-key-form')); await flush(); }
  check(posts.at(-1).url === '/api/garlic_key' && posts.at(-1).body.key === 'Ab3_def-0123456789xyz','B: Save key posts the pasted key, trimmed (memory only)');
  check(cls(rcard()).includes('ready') && !rdl().disabled,'B: the saved key turns the card green and Download is on');
  server = {...real.sandbox.SaveDemo.create('edit').state,garlic:{hasKey:true,login:{status:'done',code:null,url:null,error:null}}}; await poll();
  check(!rcard(),'The Key ready strip leaves with the next screen');
  server = real.sandbox.SaveDemo.create('login').state; await poll();
  real.click('.key-card [data-action="garlicLogin"]'); await flush();
  check(posts.at(-1).url === '/api/garlic_login','A: Log in to GarlicSaves posts /api/garlic_login (memory only)');
  check(cls(rcard()).includes('wait') && real.root.querySelector('.key-code').textContent === 'QXZT-PLMB','A: the card shows the code to approve');
  // the code page opens again through the engine (a link with target _blank does nothing in Astra XO's frame: no allow-popups)
  { const n = posts.length, again = real.root.querySelector('.key-card [data-action="keyReopen"]');
    if (again) { real.click('.key-card [data-action="keyReopen"]'); await flush(); }
    check(again && again.textContent === real.sandbox.UI_COPY.en.keyReopen && !real.root.querySelector('.key-card a') && posts.length === n + 1 && posts.at(-1).url === '/api/garlic_login'
      && cls(rcard()).includes('wait') && real.root.querySelector('.key-code').textContent === 'QXZT-PLMB','A: the code page can be opened again (a button: the engine opens it, POST /api/garlic_login; memory only)'); }
  server.garlic = {hasKey:true,login:{status:'done',code:'QXZT-PLMB',url:'',error:null}}; await poll();
  check(cls(rcard()).includes('ready') && !rdl().disabled,'A: approved on the site, the next poll turns the card green by itself');
  real.click('.main-card [data-action="download"]'); await flush();
  check(posts.at(-1).url === '/api/download','With the key ready, Download is sent (memory only)');
  // 0.8.9, the phone page: a new key is the PC's business, and the key this PC has still works
  { const ph = createHarness(false,new Map(),false,'&phone=1'); await flush();
    const sent = [], st = ph.sandbox.SaveDemo.create('download').state;
    ph.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') sent.push(url); return {ok:true,json:async()=>JSON.parse(JSON.stringify(st))}; };
    for (const status of ['pending','error']) {
      st.garlic = {hasKey:true,login:{status,code:'NEWK-CODE',url:null,error:null,replaced:null,approved:false}}; await ph.timeouts.pop().fn();
      const side = deep(ph.root.querySelector('.sidebar'));
      check(!ph.root.querySelector('.key-card') && !ph.doc.getElementById('key-change') && side.includes(ph.sandbox.UI_COPY.en.keyReady),`Phone, a login ${status} on the PC: no key card, the key counts as ready`); }
    Object.assign(st,{garlic:{hasKey:false,login:{status:null,code:null,url:null,error:null}}}); await ph.timeouts.pop().fn();
    ph.click('.key-card [data-action="garlicLogin"]'); await flush();
    check(!sent.includes('/api/garlic_login') && deep(ph.doc.getElementById('toasts')).includes(ph.sandbox.UI_COPY.en.keyOnPc),'Phone: Log in to GarlicSaves says to do it on the PC'); }
  // 0.8.9: a new key through the engine (memory only)
  { const key = login => ({hasKey:true,login:{status:null,code:null,url:null,error:null,replaced:null,...login}}), was = real.sandbox.fetch;
    real.sandbox.fetch = async(url,options = {})=>{ const r = await was(url,options);
      if (url === '/api/garlic_login') server.garlic = key({status:'pending',code:'NEWK-CODE',url:'https://garlicsaves.com/device'});
      if (url === '/api/garlic_login_cancel') server.garlic = key({});
      return {...r,json:async()=>JSON.parse(JSON.stringify(server))}; };
    server = real.sandbox.SaveDemo.create('download').state; server.garlic = key({}); await poll();
    real.click('#key-change'); await flush();
    check(posts.at(-1).url === '/api/garlic_login' && cls(rcard()).includes('wait') && real.root.querySelector('.key-code').textContent === 'NEWK-CODE','Get a new key posts /api/garlic_login: the engine opens GarlicSaves, the card shows the code');
    real.click('[data-action="keyKeep"]'); await flush();
    check(posts.at(-1).url === '/api/garlic_login_cancel' && !rcard(),'Keep my old key posts /api/garlic_login_cancel and the card goes');
    server.garlic = key({status:'done',replaced:'same'}); await poll();
    check(deep(rcard()).includes(real.sandbox.UI_COPY.en.keySameDesc),'The same key again: the card says so');
    check(real.doc.getElementById('garlic-key') && real.root.querySelector('.key-card [data-action="garlicSite"]'),'The same key again: the paste box and the dashboard button are there');
    server.garlic = key({status:'pending',code:'NEWK-CODE',url:'https://garlicsaves.com/device',approved:true}); await poll();
    check(deep(rcard()).includes(real.sandbox.UI_COPY.en.keyApproved) && !real.root.querySelector('.key-code') && !deep(real.root.querySelector('.sidebar')).includes(real.sandbox.UI_COPY.en.keyWaiting),'Approved while a task runs: the card says so and shows no code');
    // 0.8.7, the outside review of this change: once GarlicSaves approved the new key, Keep my old key would throw that key away
    check(!real.root.querySelector('[data-action="keyKeep"]'),'Approved while a task runs: Keep my old key is not offered any more');
    server.garlic = key({status:'error',error:'denied'}); await poll();
    check(cls(rcard()).includes('error') && real.root.querySelector('[data-action="keyKeep"]'),'A new key that failed: the card says so and can be put away');
    // 0.8.7, the review of the small update: an approved key that could not be saved ends as an error with approved still set
    server.garlic = key({status:'error',error:'denied',approved:true}); await poll();
    check(cls(rcard()).includes('error') && real.root.querySelector('[data-action="keyKeep"]'),'A new key that was approved but could not be saved: the card can still be put away');
    real.sandbox.fetch = was; }
  server = real.sandbox.SaveDemo.create('pair').state; server.garlic = {hasKey:false,login:{status:null,code:null,url:null,error:null}}; await poll();
  { const b = real.root.querySelector('.main-card [data-action="pair"]'), n = posts.length;
    check(b.disabled && b.attrs['aria-describedby'] === 'key-first' && real.doc.getElementById('key-first'),'Without a key Start pairing waits, with the reason');
    b.disabled = false; real.click('.main-card [data-action="pair"]'); await flush();
    check(posts.length === n,'Without a key a forced Start pairing sends nothing'); }
  server = real.sandbox.SaveDemo.create('error:no_key').state; await poll();
  check(real.root.querySelector('.main-card .key-card') && real.root.querySelector('.card-head p').textContent === real.sandbox.UI_COPY.en.errors.no_key,"Engine job error 'no_key': the key card in the error card");
  { const n = posts.length; real.click('[data-action="recover"]'); await flush();
    check(posts.length === n + 1 && posts.at(-1).url === '/api/garlic_login',"'no_key' recovery: Log in to GarlicSaves (memory only)"); }
  check(cls(rcard()).includes('wait') && !real.root.querySelector('.status-orb'),"'no_key' recovery: the error steps aside, the card waits with the code");
  server = real.sandbox.SaveDemo.create('upload').state; server.garlic = {hasKey:false,login:{status:null,code:null,url:null,error:null}}; await poll();
  { const c = real.doc.getElementById('deleted'); c.checked = true; real.dispatch('change',c); }
  real.click('[data-action="upload"]'); await flush();
  check(posts.at(-1).url === '/api/upload' && real.root.querySelector('.main-card .key-card') && real.root.querySelector('[data-action="recover"]').dataset.recovery === 'garlic_login',"HTTP 409 'no_key': the same key card and recovery");
  check(!posts.some(p=>p.url === '/api/ps5pro'),'No ps5pro request');
  console.log("PASS: GarlicSaves key card (no key, waiting code, green by itself, paste a key), Download and Pair wait for the key, 'no_key'.");
}

// Editor 0.3.2 engine (merge checklist item 4): the hint no_ipv6, the errors save_unreadable (Save Swap) and upload_changed,
// Restore original wherever an upload may use a save, the saves line that follows the engine (it prices an upload by the
// bytes it sends: the page states that rule, and counts as paid only an edit made here or an upload that stopped with
// upload_changed), and the History tags (paid, notOwn). Demo scenes in every language, then engine-shaped state through the
// real transport adapter (memory only: this fetch has no socket).
async function engine032Checks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const h = createHarness(), D = h.sandbox.SaveDemo;
  check(D.errors.includes('save_unreadable') && D.errors.includes('upload_changed'),'Demo errors include save_unreadable and upload_changed (docs/API.md backticks them)');
  check(D.create('error:save_unreadable').state.job.kind === 'patch' && D.create('error:upload_changed').state.job.kind === 'upload','Demo: save_unreadable comes from Save Swap (a patch job), upload_changed from an upload');
  check(!D.create('error:upload_changed').state.slots.some(s=>s.modified),'Demo: upload_changed follows a free upload (nothing edited here)');
  { const j = D.create('no_ipv6').state.job; check(j.kind === 'upload' && j.stage === 'waiting_console' && j.status === 'running' && j.hint === 'no_ipv6','Demo: no_ipv6 while the upload waits for the PS5'); }
  { const keys = ['noIpv6','noIpv6Desc','v6Before','v6AutoT','v6Auto','v6Btn','v6Ask','v6Busy','v6HandT','v6Hand','v6HandOther','v6Pc','v6On','v6OnUp','v6OnRun','v6Restart','v6RestartDesc','v6Refused','v6Failed','v6None','v6NoData','v6NoDataDesc','v6RouterT','v6Router','scenarios.ipv6_off','scenarios.ipv6_asks','scenarios.ipv6_no_data','scenarios.ipv6_router','uploadChangedTitle','uploadAgain','restoreHint','restoreHintAny','savesLabel','savesUnlimited','savesOff','savesLeftOne','savesLeft','savesOffNote','savesNoneNote','savesUnlimitedNote','savesRule','savesOffRule','histSaveUsed','histOutside','errors.save_unreadable','errors.upload_changed','scenarios.no_ipv6','scenarios.history','scenarios.saves_off_free'];
    const get = (o,k) => k.split('.').reduce((a,b)=>a?.[b],o);
    for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) for (const k of keys) check(typeof get(h.sandbox.UI_COPY[lang],k) === 'string' && (lang === 'en' || get(h.sandbox.UI_COPY[lang],k) !== get(h.sandbox.UI_COPY.en,k)),`${lang}/${k}: there, and translated (not the English text)`); }
  // the texts send the user to buttons by name: each language names its own Start upload, Restore original and Upload again
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    const T = h.sandbox.UI_COPY[lang];
    check([T.upload,T.restore,T.uploadAgain].every(b=>T.errors.upload_changed.includes(b)),`${lang}/upload_changed: names this page's Start upload, Restore original and Upload again`);
    check(T.savesRule.includes(T.restore) && T.savesOffRule.includes(T.restore),`${lang}/savesRule, savesOffRule: name this page's Restore original`);
  }
  check((fs.readFileSync(path.join(here,'app.js'),'utf8').match(/\bsetInterval\s*\(/g) || []).length === 1,'app.js keeps exactly one setInterval (the one-second tick)');
  const line = () => h.doc.getElementById('saves-line'), offer = () => h.doc.getElementById('restore-offer'), up = () => h.root.querySelector('.main-card [data-action="upload"]');
  for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) {
    const T = h.sandbox.UI_COPY[lang];
    h.language(lang);
    // no_ipv6: a banner above the PS5 steps while the upload waits; the steps and Cancel stay
    h.scenario('no_ipv6');
    const ban = h.doc.getElementById('no-ipv6');
    check(ban && ban.getAttribute('role') === 'alert' && ban.querySelector('strong').textContent === T.noIpv6 && deep(ban).includes(T.noIpv6Desc),`${lang}/no_ipv6: the IPv6 banner, title and text`);
    check(!deep(h.root.querySelector('.main-card')).includes(T.consoleHasSaveDesc) && h.root.querySelector('.main-card .route') && h.root.querySelector('[data-action="cancel"]'),`${lang}/no_ipv6: only that hint; the PS5 steps and Cancel stay`);
    h.scenario('waiting_console');
    check(!h.doc.getElementById('no-ipv6'),`${lang}/waiting_console: no IPv6 banner without the hint`);
    // 0.9.1: the Upload page says it before the save on the PS5 is deleted; 0.9.2: the upload turns IPv6 on by itself, so there
    // is nothing to press there, and the steps stay
    const btn = () => h.root.querySelector('[data-action="ipv6_on"]');
    h.scenario('ipv6_off');
    { const box = h.doc.getElementById('no-ipv6');
      check(box && box.getAttribute('role') === 'status' && box.querySelector('strong').textContent === T.v6AutoT && deep(box).includes(T.v6Auto) && !deep(box).includes(T.noIpv6),`${lang}/ipv6_off: the Upload page says that the upload turns it on by itself`);
      check(!btn() && !h.doc.getElementById('v6-hand'),`${lang}/ipv6_off: nothing to press and nothing to do by hand`);
      check(h.root.innerHTML.indexOf('id="no-ipv6"') < h.root.innerHTML.indexOf('class="mission-steps"') && h.doc.getElementById('deleted'),`${lang}/ipv6_off: before the step that deletes the save on the PS5`);
      check(deep(h.root.querySelector('.coach')).includes('Delete, then upload') && !deep(h.root.querySelector('.coach')).includes(T.v6Btn),`${lang}/ipv6_off: the Next line goes on as always`); }
    h.scenario('ipv6_asks');
    { const box = h.doc.getElementById('no-ipv6');
      check(box && box.getAttribute('role') === 'alert' && box.querySelector('strong').textContent === T.noIpv6 && deep(box).includes(T.v6Busy) && !btn() && h.root.querySelector('[data-action="cancel"]'),`${lang}/ipv6_asks: the upload asked Windows: choose Yes; Cancel stays`); }
    h.scenario('no_ipv6');
    { check(btn() && btn().textContent.trim() === T.v6Btn && !btn().disabled && deep(h.doc.getElementById('v6-hand')).includes(T.v6Hand),`${lang}/no_ipv6: the button, and how to do it by hand`);
      h.click('[data-action="ipv6_on"]');
      const on = h.doc.getElementById('no-ipv6');
      check(on && on.getAttribute('role') === 'status' && on.querySelector('strong').textContent === T.v6On && deep(on).includes(T.v6OnRun) && !btn() && !deep(on).includes(T.noIpv6),`${lang}/no_ipv6: the button works while the upload waits, then: start again on the PS5`); }
    h.scenario('ipv6_no_data');
    { const no = h.doc.getElementById('ipv6-no-data');
      check(no && no.querySelector('strong').textContent === T.v6NoData && deep(no).includes(T.v6NoDataDesc) && !h.doc.getElementById('no-ipv6') && h.root.querySelector('[data-action="cancel"]'),`${lang}/ipv6_no_data: the PS5 did not come for the save, start again`); }
    h.scenario('ipv6_router');
    { const no = h.doc.getElementById('ipv6-no-data');
      check(no && no.querySelector('strong').textContent === T.v6RouterT && deep(no).includes(T.v6Router) && !deep(no).includes(T.v6NoDataDesc) && !h.doc.getElementById('no-ipv6') && h.root.querySelector('[data-action="cancel"]'),`${lang}/ipv6_router: every way failed once, what is left to do`); }
    h.scenario('upload');
    check(!h.doc.getElementById('no-ipv6') && !h.doc.getElementById('ipv6-no-data'),`${lang}/upload: nothing about IPv6 when it is on`);
    // save_unreadable: its own text, and Back to editor (downloading again cannot help a Save Swap source)
    h.scenario('error:save_unreadable');
    let rec = h.root.querySelector('[data-action="recover"]');
    check(h.root.querySelector('.card-head p').textContent === T.errors.save_unreadable && T.errors.save_unreadable !== T.errors.internal,`${lang}/save_unreadable: its own text`);
    check(rec.dataset.recovery === 'dismiss' && rec.textContent === T.returnEdit && h.root.querySelectorAll('.main-card button').length === 1,`${lang}/save_unreadable: Back to editor, not Download again`);
    h.click('[data-action="recover"]');
    check(!h.root.querySelector('.status-orb') && h.root.querySelector('[data-money]') && h.doc.getElementById('scenario').value === 'error:save_unreadable',`${lang}/save_unreadable: back on the edit page, nothing started`);
    // upload_changed: its title and text; Upload again (the one primary) and Restore original (ghost) side by side
    h.scenario('error:upload_changed');
    rec = h.root.querySelector('[data-action="recover"]');
    const rb = h.root.querySelector('.main-card [data-action="restore"]');
    check(h.doc.getElementById('screen-title').textContent === T.uploadChangedTitle && T.uploadChangedTitle !== T.errorTitle && h.root.querySelector('.card-head p').textContent === T.errors.upload_changed,`${lang}/upload_changed: title and text`);
    check(rec.dataset.recovery === 'upload' && rec.textContent === T.uploadAgain && cls(rec).includes('primary') && !rec.disabled,`${lang}/upload_changed: Upload again is the one primary`);
    check(rb && rb.textContent === T.restore && cls(rb).includes('ghost') && !cls(rb).includes('primary') && !rb.disabled && rb.parent === rec.parent && rb.parent.children.indexOf(rb) < rb.parent.children.indexOf(rec),`${lang}/upload_changed: Restore original beside it, secondary`);
    h.click('.main-card [data-action="restore"]');
    check(h.doc.getElementById('scenario').value === 'restore',`${lang}/upload_changed: Restore original puts the PS5's own saves back (demo: the restore scene)`);
    h.scenario('error:upload_changed'); h.click('[data-action="recover"]');
    check(!h.root.querySelector('.status-orb') && up() && up().disabled && h.doc.getElementById('scenario').value === 'error:upload_changed',`${lang}/upload_changed: Upload again goes back to the upload page (the deletion tick first), nothing started`);
    check(offer() && deep(offer()).includes(T.restoreHintAny) && offer().querySelector('[data-action="restore"]'),`${lang}/upload_changed, then Upload again: Restore original offered on the upload page (that upload uses a save)`);
    // the upload page: the saves line in this language with the engine's rule; Restore original where the upload uses a save
    h.scenario('upload');   // a Save Swap made here, 12 saves left
    const ob = offer()?.querySelector('[data-action="restore"]');
    check(deep(line()).includes(T.savesLabel) && deep(line()).includes(T.savesLeft.replace('{n}','12')) && deep(line()).includes(T.savesRule) && T.savesLeft.includes('{n}'),`${lang}/upload: the saves line in this language, with the engine's rule`);
    check(ob && ob.textContent === T.restore && cls(ob).includes('ghost') && !ob.disabled && deep(offer()).includes(T.restoreHint),`${lang}/upload: Restore original (ghost) with what it undoes`);
    check(h.root.querySelector('.main-card').querySelectorAll('button').filter(b=>cls(b).includes('primary')).length === 1 && cls(up()).includes('primary'),`${lang}/upload: Start upload stays the one primary`);
    for (const id of ['saves_none','saves_off']) {
      h.scenario(id);
      check(cls(line()).includes('blocked') && deep(line()).includes(T[id === 'saves_off' ? 'savesOffNote' : 'savesNoneNote']) && deep(line()).includes(id === 'saves_off' ? T.savesOff : T.savesLeft.replace('{n}','0')),`${lang}/${id}: blocked, and says why in this language`);
      check(offer() && !offer().querySelector('[data-action="restore"]').disabled,`${lang}/${id}: Restore original is the way out (that upload is free)`);
    }
    for (const id of ['restore','saves_free']) {
      h.scenario(id);
      check(line() && !cls(line()).includes('blocked') && deep(line()).includes(T.savesRule) && !offer(),`${lang}/${id}: right after Restore original: the rule, no second Restore`);
    }
    // an account that is Off, right after Restore original: only the PS5's own saves can go, free; Start upload after the tick
    h.scenario('saves_off_free');
    check(line() && !cls(line()).includes('blocked') && deep(line()).includes(T.savesOff) && deep(line()).includes(T.savesOffRule) && !deep(line()).includes(T.savesRule) && !offer(),`${lang}/saves_off_free: Off, right after Restore original: only the PS5's own saves can go, no second Restore`);
    { const c = h.doc.getElementById('deleted'); c.checked = true; h.dispatch('change',c); }
    check(!up().disabled,`${lang}/saves_off_free: that upload is free, so Start upload is on after the deletion tick`);
    h.scenario('no_limits');
    check(!line() && !offer(),`${lang}/no_limits: the owner build: no saves line, no Restore offer`);
    h.scenario('uploaded');
    check(h.root.querySelector('.main-card [data-action="restore"]') && !offer(),`${lang}/uploaded: Restore original stays on the Upload complete screen`);
    // History: 1 save used; changed outside the editor; lines without paid show as before
    h.scenario('history');
    const items = h.root.querySelectorAll('.hist-item'), tags = items.map(i=>i.querySelector('.tag'));
    check(h.doc.getElementById('screen-title').textContent === 'History' && items.length === 5,`${lang}/history: the History page, five lines`);
    check(tags[0]?.textContent === T.histSaveUsed && cls(tags[0]).includes('paid') && deep(items[0].querySelector('.hist-outside')).includes(T.histOutside) && deep(items[0].querySelector('.hist-outside')).includes('sdimg_SAVEDATASARC0003') && !items[0].querySelector('.hist-changes'),`${lang}/history: paid with no change here: 1 save used, changed outside the editor: the file`);
    check(tags[1]?.textContent === T.histSaveUsed && items[1].querySelectorAll('.hist-changes li').length === 2 && items[1].querySelectorAll('.tag').length === 1 && !items[1].querySelector('.hist-outside'),`${lang}/history: paid with changes: 1 save used and the changes, no change count`);
    check(tags[2]?.textContent === '4 changes' && tags[3]?.textContent === '1 change' && tags[4]?.textContent === 'Originals restored' && cls(tags[4]).includes('warn') && !items.slice(1).some(i=>i.querySelector('.hist-outside')),`${lang}/history: lines without paid show as before`);
    h.scenario('edit');
    check(!h.root.querySelector('.hist-item') && h.root.querySelector('[data-money]'),`${lang}/history: another scene leaves the History page`);
  }
  h.language('en');
  check(h.fetches.length === 0,'0.3.2 demo scenes make zero requests');
  // engine-shaped state through the real transport adapter (memory only)
  const real = createHarness(false); await flush();
  const EN = real.sandbox.UI_COPY.en, posts = [], onPost = {};
  const copyOf = s => JSON.parse(JSON.stringify(s)), unedited = s => { s.slots.forEach(x=>{ x.modified = false; x.changes = []; delete x.swappedFrom; }); return s; };
  let server = copyOf(D.create('no_ipv6').state);
  real.sandbox.fetch = async(url,options = {})=>{
    if (options.method === 'POST') {
      posts.push(url);
      const r = onPost[url] ? onPost[url]() : null;
      return r || {ok:true,json:async()=>({job:copyOf(server.job)})};
    }
    return {ok:true,json:async()=>copyOf(server)};
  };
  const poll = () => real.timeouts.pop().fn(), rq = s => real.root.querySelector(s), rid = id => real.doc.getElementById(id);
  const rtick = () => { const c = rid('deleted'); c.checked = true; real.dispatch('change',c); };
  await poll();
  check(rid('no-ipv6') && deep(rid('no-ipv6')).includes(EN.noIpv6Desc),'Engine hint no_ipv6: the banner');
  Object.assign(server.job,{stage:'console_connected',hint:null}); await poll();
  check(!rid('no-ipv6') && rq('.timeline'),'no_ipv6 clears by itself when the PS5 connects again (the engine drops the hint)');
  // 0.9.1: state.ipv6 of the engine (engine/ipv6.py, engine/test_ipv6.py) and what the page makes of it
  { const off = {ok:false,adapter:'Ethernet',windows:false,fix:true,need:null,busy:false,last:null}, v6 = async o => { server.ipv6 = {...off,...o}; await poll(); };
    const box = () => rid('no-ipv6'), go = () => rq('[data-action="ipv6_on"]'), has = (...k) => k.every(x=>deep(box()).includes(EN[x]));
    server = copyOf(D.create('upload').state);
    const role = () => box().getAttribute('role'), coach = () => deep(rq('.coach'));
    await v6({}); check(box() && has('v6AutoT','v6Auto') && !go() && role() === 'status','Upload page, IPv6 off, this PS5 not known yet: the upload turns it on by itself');
    await v6({need:true}); check(has('v6AutoT','v6Auto') && !go(),'A PS5 that asked for IPv6 before: the same');
    await v6({need:false}); check(!box(),'A PS5 that uses IPv4: nothing is said');
    await v6({ok:null,fix:false}); check(!box(),'Not known: nothing is said');
    server.console.sameSubnet = false; await v6({}); check(!box() && rq('.subnet-warning'),'Another subnet: the subnet warning comes first, nothing about IPv6 yet');
    server.console.sameSubnet = true;
    delete server.ipv6; await poll(); check(!box(),'An engine without state.ipv6: nothing is said');
    for (const last of ['refused','failed']) { await v6({last}); check(has('v6AutoT','v6Auto') && !go(),`${last} the last time: the next upload asks again`); }
    await v6({last:'none'}); check(has('noIpv6','v6None') && !has('v6Auto') && !go() && role() === 'status','Turned on, but no address yet: said, the next upload does not ask');
    await v6({last:'restart'}); check(has('v6Restart','v6RestartDesc') && !go() && role() === 'status' && coach().includes(EN.v6Restart),'Off in Windows itself: restart this PC, and the Next line says it');
    await v6({fix:false}); check(!go() && has('noIpv6','v6Before','v6HandOther') && !has('v6Hand') && coach().includes(EN.v6HandOther),'Not Windows: no button, by hand, and the Next line says it');
    await v6({ok:true,fix:false,last:'on'}); check(has('v6On','v6OnUp') && !go(),'It is on now');
    await v6({ok:true,fix:false}); check(!box(),'It was on already: nothing is said');
    await v6({ok:null,fix:false,last:'on'}); check(!box(),'Turned on, then the network is away for a moment: nothing is said');
    // the upload starts and Windows asks: the page says to choose Yes
    server = copyOf(D.create('waiting_console').state); server.job.stage = 'preparing';
    await v6({busy:true}); check(has('noIpv6','v6Busy') && !go() && role() === 'alert' && rq('[data-action="cancel"]'),'The upload asked Windows: choose Yes; Cancel is there');
    await v6({}); check(!box(),'Then the upload goes on: nothing is said for a PS5 not known yet');
    // the button is left for an upload that waits without IPv6
    server.job.stage = 'waiting_console'; await v6({}); check(!box(),'While an upload waits, a PS5 that did not ask for IPv6: nothing is said');
    await v6({need:true}); check(box() && has('noIpv6','noIpv6Desc','v6Ask') && go() && !go().disabled && rq('.route'),'While an upload waits for a PS5 that asked before: said at once, with the button');
    await v6({need:true,busy:true}); check(has('v6Busy') && go().disabled,'Windows is asking: the button waits');
    for (const [last,key] of [['refused','v6Refused'],['failed','v6Failed'],['none','v6None']]) { await v6({need:true,last}); check(has('noIpv6',key) && !go().disabled,`${last}: said, and the button can be pressed again`); }
    // a click posts once; the details stay open over a poll
    rid('v6-hand').open = true; await v6({need:true,busy:true}); check(rid('v6-hand').open,'By hand stays open when the page is drawn again');
    await v6({need:true});
    const n = posts.length; real.click('[data-action="ipv6_on"]'); await flush();
    check(posts.length === n + 1 && posts.at(-1) === '/api/ipv6_on','The button posts /api/ipv6_on once while the upload runs');
    Object.assign(server.job,{stage:'transferring',progress:{files:1,total:4,percent:25}}); await poll(); check(!box(),'While files move: nothing is said');
    Object.assign(server.job,{stage:'waiting_console',progress:null,hint:'ipv6_no_data'}); await v6({ok:true,fix:false,need:true}); check(rid('ipv6-no-data') && deep(rid('ipv6-no-data')).includes(EN.v6NoDataDesc) && !box(),'Hint ipv6_no_data: its own banner');
    server.job.hint = 'ipv6_router'; await poll(); check(rid('ipv6-no-data') && deep(rid('ipv6-no-data')).includes(EN.v6Router) && !box(),'Hint ipv6_router: every way failed once');
    Object.assign(server.job,{stage:'console_connected',hint:null}); await poll(); check(!rid('ipv6-no-data'),'... gone when the PS5 starts again');
    posts.length = n; }
  // save_unreadable as job_swap raises it: a patch job, the reason in the detail
  server = copyOf(D.create('edit').state);
  Object.assign(server.job,{id:7,kind:'patch',status:'error',stage:'patching',error:{code:'save_unreadable',detail:'That save cannot be swapped in: it is damaged or not a GTA VI story save (SaveError: layout_changed). Choose another save.'}});
  await poll();
  check(rq('.card-head p').textContent === EN.errors.save_unreadable && deep(rq('.error-detail')).includes('(SaveError: layout_changed)'),"Engine error save_unreadable: its text, the engine's reason under it");
  { const n = posts.length; real.click('[data-action="recover"]'); await flush(); await poll();
    check(posts.length === n && !rq('.status-orb') && rq('[data-money]'),'save_unreadable: Back to editor sends nothing and stays in the editor'); }
  // upload_changed after a free upload, 1 save left; then that last save is used meanwhile (by another upload of the same
  // Astra XO account), so the upload page that Upload again opens has no save left. (With no save left at the error page,
  // Restore original is its one way on: reviewChecks.)
  server = unedited(copyOf(D.create('upload').state)); server.limits = {mode:'limited',limit:20,used:19,left:1};
  Object.assign(server.job,{id:8,kind:'upload',status:'error',stage:'waiting_console',error:{code:'upload_changed',detail:ENGINE_DETAIL.pay}});
  await poll();
  check(rid('screen-title').textContent === EN.uploadChangedTitle && rq('.card-head p').textContent === EN.errors.upload_changed && deep(rq('.error-detail')).includes('changed after Upload was pressed'),'Engine error upload_changed: title, text, the engine detail');
  { const n = posts.length; real.click('[data-action="recover"]'); await flush();
    server.limits = {mode:'limited',limit:20,used:20,left:0}; await poll();
    check(posts.length === n && rid('saves-line') && cls(rid('saves-line')).includes('blocked'),'upload_changed, Upload again, no saves left: the upload page, blocked (that upload uses a save), nothing sent'); }
  check(rid('restore-offer') && deep(rid('restore-offer')).includes(EN.restoreHintAny) && !rq('.restore-offer [data-action="restore"]').disabled,'... Restore original offered (nothing was edited here)');
  rtick();
  check(rq('.main-card [data-action="upload"]').disabled,'... Start upload stays off after the deletion tick');
  { const n = posts.length; rq('.main-card [data-action="upload"]').disabled = false; real.click('.main-card [data-action="upload"]'); await flush();
    check(posts.length === n,'... a forced Start upload sends nothing'); }
  onPost['/api/restore'] = () => { server = unedited(copyOf(server)); Object.assign(server.job,{id:server.job.id + 1,kind:'restore',status:'done',stage:'ready_to_upload',error:null}); return null; };
  real.click('.restore-offer [data-action="restore"]'); await flush();
  check(posts.at(-1) === '/api/restore','Restore original on the upload page posts /api/restore (memory only)');
  check(rid('saves-line') && !cls(rid('saves-line')).includes('blocked') && !rid('restore-offer') && deep(rid('saves-line')).includes(EN.savesRule),'After Restore original: the upload is free again, no second Restore');
  rtick(); check(!rq('.main-card [data-action="upload"]').disabled,'After Restore original: Start upload is on after the deletion tick');
  real.click('.main-card [data-action="upload"]'); await flush();
  check(posts.at(-1) === '/api/upload','After Restore original: the upload is sent (memory only)');
  // and from the error page itself
  server = unedited(copyOf(D.create('upload').state));
  Object.assign(server.job,{id:30,kind:'upload',status:'error',stage:'waiting_console',error:{code:'upload_changed',detail:'x'}});
  await poll();
  real.click('.main-card [data-action="restore"]'); await flush();
  check(posts.at(-1) === '/api/restore' && rq('.main-card [data-action="upload"]') && !rid('restore-offer'),'upload_changed: Restore original on the error page posts /api/restore, then the upload page (free)');
  // nothing edited here and not just restored: the engine decides by the bytes, so nothing is blocked; it may refuse. The
  // line states the rule; an account that is Off has no save to use, so its line says only the PS5's own saves can go.
  for (const lim of [{mode:'limited',limit:20,used:20,left:0},{mode:'off',limit:0,used:0,left:0}]) {
    server = unedited(copyOf(D.create('upload').state)); server.limits = lim; server.job.id = 40 + posts.length; await poll();
    check(!cls(rid('saves-line')).includes('blocked') && rid('restore-offer') && deep(rid('restore-offer')).includes(EN.restoreHintAny),`Nothing edited, ${lim.mode}: not blocked (the engine decides by the bytes), Restore original offered`);
    for (const lang of Object.keys(real.sandbox.UI_LANGUAGES)) {
      const T = real.sandbox.UI_COPY[lang], off = lim.mode === 'off';
      real.language(lang);
      check(deep(rid('saves-line')).includes(off ? T.savesOffRule : T.savesRule) && !deep(rid('saves-line')).includes(off ? T.savesRule : T.savesOffRule),`${lang}/nothing edited, ${lim.mode}: the saves line states ${off ? 'that only the PS5\'s own saves can go' : 'the rule'}`);
    }
    real.language('en');
  }
  onPost['/api/upload'] = () => { Object.assign(server.job,{id:server.job.id + 1,kind:'upload',status:'error',stage:'preparing',error:{code:'saves_off',detail:'The GTA VI Save Editor is not switched on for your account.'}}); return null; };
  rtick(); real.click('.main-card [data-action="upload"]'); await flush();
  check(posts.at(-1) === '/api/upload' && rq('.card-head p').textContent === EN.errors.saves_off && rq('[data-action="recover"]').dataset.recovery === 'dismiss','... the upload goes and the engine has the last word (saves_off: Back to editor)');
  delete onPost['/api/upload'];
  // unlimited: no save is counted against anything, so no Restore offer
  server = copyOf(D.create('upload').state); server.limits = {mode:'unlimited',limit:null,used:3,left:null}; server.job.id = 60; await poll();
  check(rid('saves-line') && deep(rid('saves-line')).includes(EN.savesUnlimited) && deep(rid('saves-line')).includes(EN.savesUnlimitedNote) && !rid('restore-offer'),'Unlimited: the unlimited line, no Restore offer');
  // no refund promise: a held save comes back only when Astra XO answers the refund (axo_limits.refund is best effort)
  check(!/get (the |your )?saves? back|get it back|if (it|the upload) fails/i.test(Object.entries(EN).filter(([k])=>/^saves|^restoreHint/.test(k)).map(([,v])=>v).join(' ') + fs.readFileSync(path.join(here,'app.js'),'utf8')),'No refund promise on the page');
  // History as the engine writes it (read_history)
  onPost['/api/history'] = () => ({ok:true,json:async()=>({items:[
    {t:1795900000,console:'PS5',account:'A',owner:'a',restored:false,paid:true,notOwn:['sdimg_SAVEDATAPlayer','sdimg_SAVEDATASARC0002'],slots:[]},
    {t:1795800000,console:'PS5',account:'B',owner:'b',restored:false,paid:true,notOwn:['sdimg_SAVEDATASARC0004'],slots:[{file:'sdimg_SAVEDATASARC0001',subtitle:'S',changes:[{kind:'bank',from:1,to:2}]}]},
    {t:1795700000,console:'PS5',account:'C',owner:'c',restored:true,paid:false,notOwn:[],slots:[]},
    {t:1795600000,console:'PS5',account:'D',owner:'d',restored:true,slots:[]},
    {t:1795500000,console:'PS5',account:'E',owner:'e',restored:false,slots:[{file:'f',subtitle:'S',changes:[{kind:'cash',from:1,to:2},{kind:'bank',from:3,to:4}]}]},
    {t:1795400000,console:'PS5',account:'F',owner:'f',restored:false,slots:[]},
    {t:1795300000,console:'PS5',account:'G',owner:'g',restored:false,notOwn:['sdimg_SAVEDATASARC0005'],slots:[]}]})});
  server = copyOf(D.create('edit').state); server.job.id = 70; await poll();
  real.click('#nav-history'); await flush();
  { const it = real.root.querySelectorAll('.hist-item'), tag = i => it[i].querySelector('.tag')?.textContent, out = i => deep(it[i].querySelector('.hist-outside'));
    check(posts.at(-1) === '/api/history' && it.length === 7,'Engine History: seven lines (memory only)');
    check(!it[6].querySelector('.tag') && out(6).includes(EN.histOutside) && out(6).includes('sdimg_SAVEDATASARC0005'),'History notOwn with no change listed (no paid): changed outside the editor instead of 0 changes');
    check(tag(0) === EN.histSaveUsed && out(0).includes('sdimg_SAVEDATAPlayer, sdimg_SAVEDATASARC0002') && !it[0].querySelector('.hist-changes'),'History paid, no change: 1 save used, changed outside the editor: both files');
    check(tag(1) === EN.histSaveUsed && it[1].querySelectorAll('.hist-changes li').length === 1 && !it[1].querySelector('.hist-outside'),'History paid with a change: the change, no outside line');
    check(tag(2) === 'Originals restored' && tag(3) === 'Originals restored' && tag(4) === '2 changes' && tag(5) === '0 changes' && !it.slice(2,6).some(i=>i.querySelector('.hist-outside')),'History free (paid false) and lines without paid: as before'); }
  console.log('PASS: 0.3.2 engine page work (no_ipv6 and the automatic IPv6 of 0.9.2, save_unreadable, upload_changed with Restore original, the saves line by the engine\'s rule, History paid / notOwn).');
}

// 0.3.2 merge review: what the independent checks found, each against an engine-shaped fake (job POSTs answer {"job": <id>},
// as engine/app.py does; memory only, no socket) and the demo scenes in every language.
//  - a failed Log in to GarlicSaves on a PC that has a key (GarlicSaves rejected it) shows in the key card
//  - Open the page again asks the engine (POST /api/garlic_login while the login waits): Astra XO's frame cannot open a window
//  - Retry after an account switch sends that account again; an account job the page did not start offers Choose account;
//    HTTP 409 bad_account offers Choose account; /api/account is never posted without an account
//  - Back to editor opens the editor, also when prepared changes wait for upload
//  - upload_changed with no save to use (Off, none left): Restore original is the one way on, the text leaves Upload again out
//    (0.3.2 final check: also the engine's detail, of which only its first sentence shows, the file that changed)
//  - the engine's real HTTP 409 no_key (POST /api/account): the key card, then Retry re-posts the same account
async function reviewChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const copyOf = s => JSON.parse(JSON.stringify(s));
  const h = createHarness(), D = h.sandbox.SaveDemo, EN = h.sandbox.UI_COPY.en, langs = Object.keys(h.sandbox.UI_LANGUAGES);
  const STATE_ANSWER = ['/api/garlic_login','/api/garlic_key','/api/console','/api/forget_account','/api/choose_account'];
  function engine(real, initial) {      // the engine's answers: public_state for the key routes, {"job": <id>} for a job
    const e = {state:copyOf(initial),posts:[],on:{}};
    real.sandbox.fetch = async(url,options = {})=>{
      if (options.method !== 'POST') return {ok:true,json:async()=>copyOf(e.state)};
      const body = JSON.parse(options.body || '{}');
      e.posts.push({url,body});
      const r = e.on[url] ? e.on[url](body) : null;
      if (r && r.status) return {ok:false,status:r.status,json:async()=>({error:r.error,detail:r.detail || ''})};
      if (r) return {ok:true,json:async()=>copyOf(r)};
      return {ok:true,json:async()=>(STATE_ANSWER.includes(url) ? copyOf(e.state) : {job:e.state.job.id})};
    };
    return e;
  }
  const open = async() => { const real = createHarness(false); await flush(); return real; };
  const poll = real => real.timeouts.pop().fn();
  const paste = async(real, key) => { const input = real.doc.getElementById('garlic-key'); input.value = key; real.dispatch('input',input); real.dispatch('submit',real.doc.getElementById('garlic-key-form')); await flush(); };
  const done = {hasKey:true,login:{status:'done',code:null,url:null,error:null}};

  // 1. A failed "Log in to GarlicSaves" with a key on this PC (GarlicSaves rejected it): the key card says so, with the reason
  { const real = await open(), rq = s => real.root.querySelector(s), card = () => rq('.key-card');
    const s = D.create('download').state;
    s.garlic = {hasKey:true,login:{status:null,code:null,url:null,error:null}};
    Object.assign(s.job,{id:5,kind:'download',status:'error',stage:'connecting',error:{code:'key_rejected',detail:'GarlicSaves rejected this app’s key.'}});
    const srv = engine(real,s);
    srv.on['/api/garlic_login'] = () => ({status:409,error:'login_failed',detail:'GarlicSaves answered 503'});
    await poll(real);
    const rec = rq('[data-action="recover"]');
    check(rec && rec.dataset.recovery === 'garlic_login' && rec.textContent === EN.keyLogin,'key_rejected with a key on this PC: the recovery is Log in to GarlicSaves');
    real.click('[data-action="recover"]'); await flush();
    check(srv.posts.at(-1).url === '/api/garlic_login' && card() && cls(card()).includes('error') && deep(card()).includes(EN.keyLoginFailed) && deep(card()).includes('GarlicSaves answered 503'),'Failed login, key on this PC: the key card says the login did not finish, with the reason (it said nothing before)');
    check(card().querySelector('[data-action="garlicLogin"]') && real.doc.getElementById('garlic-key-form') && !rq('.error-title'),'... with both ways on (Log in again, paste a key); the key_rejected page stepped aside');
    await poll(real);
    check(cls(card()).includes('error') && deep(card()).includes('GarlicSaves answered 503'),'... and it stays through the next state poll');
    for (const lang of langs) { real.language(lang); check(deep(card()).includes(real.sandbox.UI_COPY[lang].keyLoginFailed),`${lang}: the failed login in this language`); }
    real.language('en');
    srv.on['/api/garlic_login'] = () => { srv.state.garlic = {hasKey:true,login:{status:'pending',code:'QXZT-PLMB',url:'https://garlicsaves.com/device?user_code=QXZT-PLMB',error:null}}; return null; };
    real.click('.key-card [data-action="garlicLogin"]'); await flush();
    check(srv.posts.at(-1).url === '/api/garlic_login' && cls(card()).includes('wait') && !deep(card()).includes('GarlicSaves answered 503'),'Log in again: the card waits with the new code, the old failure is gone');
    // the Health check row of a rejected key, after an earlier login on this run (login status done)
    srv.state = copyOf(D.create('edit').state); srv.state.garlic = copyOf(done);
    srv.on['/api/garlic_login'] = () => ({status:409,error:'login_failed',detail:'unexpected login address'});
    srv.on['/api/diagnose'] = () => ({t:1795400000,checks:[{id:'key',title:'GarlicSaves key',status:'fail',detail:'GarlicSaves rejected the key saved on this PC',fix:'Log in to GarlicSaves again'}]});
    await poll(real);
    real.click('#nav-health'); await flush();
    const fix = rq('.health-item [data-action="garlicLogin"]');
    real.click('.health-item [data-action="garlicLogin"]'); await flush();
    check(fix && srv.posts.at(-1).url === '/api/garlic_login' && real.doc.getElementById('screen-title').textContent === 'Health check' && card() && cls(card()).includes('error') && deep(card()).includes('unexpected login address'),'Health check, a rejected key, an earlier login done: a failed Log in to GarlicSaves shows in the key card above the page');
    srv.on['/api/garlic_key'] = () => { srv.state.garlic = copyOf(done); return null; };
    await paste(real,'Ab3_def-0123456789xyz');
    check(srv.posts.at(-1).url === '/api/garlic_key' && cls(card()).includes('ready') && !deep(card()).includes('unexpected login address'),'A key pasted after a failed login: the card turns green (Key ready), the failure is gone');
    // no key on this PC (as before): a failed login, then the key arrives by itself: the failure goes with it
    srv.state = copyOf(D.create('login').state);
    srv.on['/api/garlic_login'] = () => ({status:409,error:'login_failed',detail:'GarlicSaves answered 502'});
    await poll(real); real.click('#nav-health'); await flush(); real.click('[data-action="closeView"]');
    real.click('.key-card [data-action="garlicLogin"]'); await flush();
    check(cls(card()).includes('error') && deep(card()).includes('GarlicSaves answered 502'),'No key on this PC: a failed login shows in the card (as before)');
    srv.state.garlic = copyOf(done); await poll(real);
    check(cls(card()).includes('ready') && !deep(card()).includes('GarlicSaves answered 502'),'... then the key arrives (state poll): green, the failure is gone');
  }

  // 2. Open the page again: a button; the engine opens the code page again (POST /api/garlic_login while the login waits)
  { const real = await open(), rq = s => real.root.querySelector(s), card = () => rq('.key-card');
    const s = D.create('key_wait').state;
    s.garlic.login.url = 'https://garlicsaves.com/device?user_code=WDJB-MJHT';
    const srv = engine(real,s);
    await poll(real);
    for (const lang of langs) {
      real.language(lang);
      const b = rq('.key-card [data-action="keyReopen"]');
      check(b && b.textContent === real.sandbox.UI_COPY[lang].keyReopen && cls(b).includes('link-btn') && !b.disabled && !rq('.key-card a') && !real.root.querySelectorAll('[target]').length,`${lang}/key_wait (engine state): Open the page again is a button, no link that opens a window`);
    }
    real.language('en');
    real.click('.key-card [data-action="keyReopen"]'); await flush();
    check(srv.posts.length === 1 && srv.posts[0].url === '/api/garlic_login' && deep(real.doc.getElementById('toasts')).includes(EN.keySiteOpened) && cls(card()).includes('wait') && rq('.key-code').textContent === 'WDJB-MJHT','Open the page again: POST /api/garlic_login (the engine opens the code page again), a toast says so, the card still waits (memory only)');
    srv.on['/api/garlic_login'] = () => ({status:500,error:'internal',detail:'no browser on this PC'});
    real.click('.key-card [data-action="keyReopen"]'); await flush();
    check(deep(real.doc.getElementById('toasts')).includes('no browser on this PC') && cls(card()).includes('wait'),'Open the page again that fails: a toast with the reason, the card still waits');
    srv.state.garlic.login.url = 'https://example.invalid/device'; await poll(real);
    check(!rq('.key-card [data-action="keyReopen"]') && cls(card()).includes('wait'),'A code page that is not on garlicsaves.com: no Open the page again');
  }
  for (const lang of langs) { h.language(lang); h.scenario('key_wait'); h.click('.key-card [data-action="keyReopen"]'); }
  check(h.fetches.length === 0 && deep(h.doc.getElementById('toasts')).includes('would open again'),'Demo: Open the page again only says so (no request)');
  h.language('en');

  // 3. Account switches: Retry sends the same account; an account job the page did not start offers Choose account
  { const real = await open(), rq = s => real.root.querySelector(s), rid = id => real.doc.getElementById(id);
    const srv = engine(real,D.create('edit').state);
    let next = 20;
    const fail = (kind, code) => { srv.state.job = {...srv.state.job,id:++next,kind,status:'error',stage:'decrypting',error:{code,detail:'[test] '+code},log:[]}; return null; };
    srv.on['/api/account'] = body => Number.isInteger(body.entryId) ? fail(body.entryId === 2 ? 'download' : 'account','download_failed') : {status:409,error:'bad_account'};
    await poll(real);
    real.click('#switch-account'); await flush();
    real.click('[data-action="switchTo"][data-entry="2"]'); await flush();
    let rec = rq('[data-action="recover"]');
    check(srv.posts.at(-1).url === '/api/account' && srv.posts.at(-1).body.entryId === 2 && rec && rec.dataset.recovery === 'account' && rec.textContent === EN.retry,'A failed account switch (the download /api/account started for an account not on this PC yet): Retry sends that account again');
    real.click('[data-action="recover"]'); await flush();
    check(srv.posts.at(-1).url === '/api/account' && srv.posts.at(-1).body.entryId === 2 && rq('[data-action="recover"]').dataset.recovery === 'account','... Retry posts /api/account with the same entryId, and again after that (memory only)');
    // an engine that restarted numbers its jobs from the start again: another kind of job with that number is not the switch,
    // and once the page has lost the engine (offline) it forgets the switch
    { const keep = copyOf(srv.state);
      Object.assign(srv.state.job,{kind:'upload',stage:'preparing',error:{code:'upload_failed',detail:'[test] upload_failed'}});
      await poll(real);
      check(rq('[data-action="recover"]')?.dataset.recovery === 'upload','An upload with the job number of the account switch: its own Retry, not the switch');
      srv.state = copyOf(keep);
      const fetchOk = real.sandbox.fetch;
      real.sandbox.fetch = async()=>{ throw new Error('Simulated engine restart'); };
      await poll(real); await poll(real); await poll(real);
      check(real.root.innerHTML.includes(EN.offline),'(the engine is gone for a moment: offline)');
      real.sandbox.fetch = fetchOk; await poll(real);
      check(rq('[data-action="recover"]')?.dataset.recovery === 'download','After the page was offline, a download error with the switch\'s job number: a plain download Retry'); }
    // an 'account' job the page did not start: restore_session resumed an unlock after a restart (the page cannot know the account)
    srv.state = copyOf(D.create('edit').state); Object.assign(srv.state,{user:null,slots:[]});
    Object.assign(srv.state.job,{id:40,kind:'account',status:'error',stage:'decrypting',error:{code:'garlic_busy',detail:'[test] garlic_busy'}});
    await poll(real);
    rec = rq('[data-action="recover"]');
    check(rec && rec.dataset.recovery === 'accounts' && rec.textContent === EN.chooseAccount,'An account job the page did not start (restore_session): Choose account, not a Retry without the account');
    { const n = srv.posts.length; real.click('[data-action="recover"]'); await flush();
      check(srv.posts.length === n && rid('screen-title').textContent === 'Switch account' && !rq('.error-title'),'... it opens Switch account, nothing sent'); }
    real.click('[data-action="switchTo"][data-entry="1"]'); await flush();
    check(srv.posts.at(-1).url === '/api/account' && srv.posts.at(-1).body.entryId === 1 && rq('[data-action="recover"]').dataset.recovery === 'account','... choosing the account there sends it; its Retry then sends it again (memory only)');
    // key_rejected on an account job restore_session resumed, a login done since: its retry too is Choose account
    { const keep = srv.state;
      srv.state = copyOf(D.create('edit').state); Object.assign(srv.state,{user:null,slots:[],garlic:copyOf(done)});
      Object.assign(srv.state.job,{id:45,kind:'account',status:'error',stage:'decrypting',error:{code:'key_rejected',detail:'[test] key_rejected'}});
      await poll(real);
      check(rq('[data-action="recover"]')?.dataset.recovery === 'accounts','key_rejected on an account job the page did not start, a login done since: Choose account');
      srv.state = keep; await poll(real); }
    // HTTP 409 bad_account (the account left the list meanwhile): Choose account, never the same Retry again
    srv.on['/api/account'] = () => ({status:409,error:'bad_account'});
    real.click('[data-action="recover"]'); await flush();
    rec = rq('[data-action="recover"]');
    check(srv.posts.at(-1).body.entryId === 1 && rec && rec.dataset.recovery === 'accounts' && rec.textContent === EN.chooseAccount,'HTTP 409 bad_account: Choose account, not a Retry loop');
    { const n = srv.posts.length; real.click('[data-action="recover"]'); await flush();
      check(srv.posts.length === n && rid('screen-title').textContent === 'Switch account','... it opens Switch account, nothing sent'); }
    // no_key on an account job restore_session resumed: the key card; with the key saved, Choose account (no account to resend)
    srv.state = copyOf(D.create('edit').state); Object.assign(srv.state,{user:null,slots:[],garlic:{hasKey:false,login:{status:null,code:null,url:null,error:null}}});
    Object.assign(srv.state.job,{id:50,kind:'account',status:'error',stage:'decrypting',error:{code:'no_key',detail:'This PC has no GarlicSaves key yet.'}});
    srv.on['/api/garlic_key'] = () => { srv.state.garlic = copyOf(done); return null; };
    real.click('[data-action="closeView"]'); await poll(real);
    check(rq('.main-card .key-card') && rq('[data-action="recover"]').dataset.recovery === 'garlic_login','no_key on an account job restore_session resumed: the key card in the error card');
    await paste(real,'Ab3_def-0123456789xyz');
    rec = rq('[data-action="recover"]');
    check(srv.posts.at(-1).url === '/api/garlic_key' && rec && rec.dataset.recovery === 'accounts' && rec.textContent === EN.chooseAccount,'... with the key saved: Choose account (the page does not know that account)');
    // switch to 2, its Retry, switch to 1 from Switch account, its Retry (bad_account); Choose account sends nothing
    check(srv.posts.filter(p=>p.url === '/api/account').map(p=>p.body.entryId).join(',') === '2,2,1,1','/api/account is never posted without an account (entryId): 2, 2, 1, 1');
  }
  for (const lang of langs) {
    const T = h.sandbox.UI_COPY[lang];
    h.language(lang); h.scenario('account_error');
    const rec = h.root.querySelector('[data-action="recover"]');
    check(rec && rec.dataset.recovery === 'accounts' && rec.textContent === T.chooseAccount && (lang === 'en' || T.chooseAccount !== EN.chooseAccount),`${lang}/account_error: Choose account, in this language`);
    check(h.root.querySelector('.card-head p').textContent === T.errors.garlic_busy,`${lang}/account_error: the error's own text`);
    h.click('[data-action="recover"]');
    check(h.doc.getElementById('screen-title').textContent === 'Switch account' && !h.root.querySelector('.error-title') && h.doc.getElementById('scenario').value === 'account_error',`${lang}/account_error: Choose account opens Switch account, nothing started`);
  }
  h.language('en');

  // 4. Back to editor opens the editor, also when prepared changes wait for upload (it opened the upload page before)
  { const real = await open(), rq = s => real.root.querySelector(s);
    const srv = engine(real,D.create('upload').state);    // a Save Swap prepared, waiting for upload
    await poll(real);
    for (const [code, kind] of [['save_unreadable','patch'],['no_change','patch'],['saves_none','upload'],['saves_off','upload']]) {
      if (kind === 'patch') real.click('[data-action="editAgain"]');      // back on the edit page; the changes stay prepared
      Object.assign(srv.state.job,{id:srv.state.job.id + 1,kind,status:'error',stage:kind === 'patch' ? 'patching' : 'preparing',error:{code,detail:'[test] '+code}});
      await poll(real);
      const rec = rq('[data-action="recover"]'), n = srv.posts.length;
      check(rec && rec.dataset.recovery === 'dismiss' && rec.textContent === EN.returnEdit,`${code}, prepared changes waiting: Back to editor`);
      real.click('[data-action="recover"]'); await flush();
      check(srv.posts.length === n && rq('[data-money]') && rq('.prepared-note') && !rq('.main-card [data-action="upload"]') && real.doc.getElementById('screen-title').textContent === EN.editTitle,`${code}, prepared changes waiting: Back to editor opens the editor (the prepared changes noted there), not the upload page`);
      real.click('[data-action="toUpload"]');
      check(rq('.main-card [data-action="upload"]'),`${code}: Go to upload on the editor still leads to the upload page`);
    }
  }

  // 5. upload_changed with no save to use (Off, none left): Restore original is the one way on, the text leaves Upload again out;
  //    with the engine's real detail (ENGINE_DETAIL), of which only the first sentence shows (0.3.2 final check)
  for (const lang of langs) {
    const T = h.sandbox.UI_COPY[lang];
    check(T.uploadChangedNoSave.includes(T.upload) && T.uploadChangedNoSave.includes(T.restore) && !T.uploadChangedNoSave.includes(T.uploadAgain) && (lang === 'en' || T.uploadChangedNoSave !== EN.uploadChangedNoSave),`${lang}/uploadChangedNoSave: names this page's Start upload and Restore original, not Upload again; translated`);
    check(['upload_changed_none','account_error'].every(id=>T.scenarios[id] && (lang === 'en' || T.scenarios[id] !== EN.scenarios[id])),`${lang}: the review's demo scenes have translated labels`);
    h.language(lang); h.scenario('upload_changed_none');
    const main = h.root.querySelector('.main-card'), rec = h.root.querySelector('[data-action="recover"]');
    check(h.doc.getElementById('screen-title').textContent === T.uploadChangedTitle && h.root.querySelector('.card-head p').textContent === T.uploadChangedNoSave,`${lang}/upload_changed_none: its title, and the text for no save to use`);
    check(rec && rec.dataset.recovery === 'restore' && rec.textContent === T.restore && cls(rec).includes('primary') && main.querySelectorAll('button').length === 1 && !main.querySelector('[data-action="restore"]') && !deep(main).includes(T.uploadAgain),`${lang}/upload_changed_none: Restore original is the one button (no Upload again)`);
    h.click('[data-action="recover"]');
    check(h.doc.getElementById('scenario').value === 'restore',`${lang}/upload_changed_none: Restore original puts the PS5's own saves back (demo: the restore scene)`);
  }
  h.language('en');
  check(h.fetches.length === 0,'Review demo scenes make zero requests');
  // the engine's own detail (ENGINE_DETAIL): still the text of engine/app.py guard_detail (its string literals joined)
  { const py = fs.readFileSync(path.join(here,'../engine/app.py'),'utf8').replace(/'\s*\n\s*'/g,'').replace(/\\'/g,"'");
    const base = ENGINE_DETAIL.none.slice(0,-1), tail = ENGINE_DETAIL.pay.slice(base.length);
    check(ENGINE_DETAIL.pay.startsWith(base) && !base.includes(EN.uploadAgain) && tail.includes(EN.uploadAgain) && py.includes(`'${base.replace('sdimg_SAVEDATASARC0001','%s')}'`) && py.includes(`'${tail}'`),"The selftest's copies of upload_changed's detail are engine/app.py guard_detail's text"); }
  const fileLine = ENGINE_DETAIL.pay.slice(0,ENGINE_DETAIL.pay.indexOf(' Press '));     // its first sentence: which file changed
  for (const lim of [{mode:'off',limit:0,used:0,left:0},{mode:'limited',limit:20,used:20,left:0}]) for (const [sent,detail] of Object.entries(ENGINE_DETAIL)) {
    const real = await open(), rq = s => real.root.querySelector(s), rid = id => real.doc.getElementById(id);
    const s = D.create('error:upload_changed').state;
    s.limits = lim; s.job.id = 31;
    s.job.error.detail = detail;      // the engine's real text: none when it knew there was no save to use, pay when it did not yet
    const srv = engine(real,s);
    srv.on['/api/restore'] = () => { srv.state.job = {...srv.state.job,id:32,kind:'restore',status:'done',stage:'ready_to_upload',error:null}; return null; };
    await poll(real);
    const rec = rq('[data-action="recover"]');
    check(rec && rec.dataset.recovery === 'restore' && rec.textContent === EN.restore && rq('.card-head p').textContent === EN.uploadChangedNoSave && !rq('.main-card [data-action="restore"]') && !deep(rq('.main-card')).includes(EN.uploadAgain),`Engine upload_changed, ${lim.mode} with no save left (detail ${sent}): Restore original is the one button, the text without Upload again`);
    check(rq('.error-detail') && rq('.error-detail').textContent === fileLine,`... of the engine's detail only its first sentence, the file that changed (detail ${sent})`);
    real.click('[data-action="recover"]'); await flush();
    check(srv.posts.length === 1 && srv.posts[0].url === '/api/restore' && rid('saves-line') && !cls(rid('saves-line')).includes('blocked') && rq('.main-card [data-action="upload"]'),`... Restore original posts /api/restore, then the upload page, free (memory only)`);
  }
  for (const lim of [{mode:'limited',limit:20,used:19,left:1},{mode:'unlimited',limit:null,used:3,left:null},null]) {
    const real = await open(), rq = s => real.root.querySelector(s), label = lim ? lim.mode + (lim.left === null ? '' : ', ' + lim.left + ' left') : 'no limits';
    const s = D.create('error:upload_changed').state;
    s.limits = lim; s.job.id = 33;
    s.job.error.detail = ENGINE_DETAIL.pay;     // the engine's real text for an account that can pay, or whose limits are not known
    engine(real,s);
    await poll(real);
    const rec = rq('[data-action="recover"]'), rb = rq('.main-card [data-action="restore"]');
    check(rec && rec.dataset.recovery === 'upload' && rec.textContent === EN.uploadAgain && rb && cls(rb).includes('ghost') && rq('.card-head p').textContent === EN.errors.upload_changed,`Engine upload_changed, ${label}: as before, Upload again and Restore original beside it`);
    check(rq('.error-detail') && rq('.error-detail').textContent === ENGINE_DETAIL.pay,`Engine upload_changed, ${label}: the engine's detail in full (its Upload again is a button here)`);
  }

  // 6. The engine's real HTTP 409 no_key: POST /api/account (an account switch); the key card, then Retry re-posts that account
  { const real = await open(), rq = s => real.root.querySelector(s);
    const s = D.create('edit').state;
    s.garlic = {hasKey:false,login:{status:null,code:null,url:null,error:null}};
    const srv = engine(real,s);
    srv.on['/api/account'] = () => { if (!srv.state.garlic.hasKey) return {status:409,error:'no_key',detail:'This PC has no GarlicSaves key yet.'}; srv.state.job = {...srv.state.job,id:61,kind:'account',status:'running',stage:'decrypting',error:null,log:[]}; return null; };
    srv.on['/api/garlic_key'] = () => { srv.state.garlic = copyOf(done); return null; };
    await poll(real);
    real.click('#switch-account'); await flush();
    real.click('[data-action="switchTo"][data-entry="2"]'); await flush();
    check(srv.posts.at(-1).url === '/api/account' && srv.posts.at(-1).body.entryId === 2 && rq('.main-card .key-card') && rq('.card-head p').textContent === EN.errors.no_key && rq('[data-action="recover"]').dataset.recovery === 'garlic_login',"HTTP 409 'no_key' from POST /api/account (where the engine sends it): the key card in the error card");
    await paste(real,'Ab3_def-0123456789xyz');
    const rec = rq('[data-action="recover"]');
    check(srv.posts.at(-1).url === '/api/garlic_key' && rec && rec.dataset.recovery === 'account' && rec.textContent === EN.retry,'... with the key saved: Retry');
    real.click('[data-action="recover"]'); await flush();
    check(srv.posts.at(-1).url === '/api/account' && srv.posts.at(-1).body.entryId === 2 && rq('.running'),'... Retry re-posts the same account ({"entryId": 2}); the engine answers {"job": 61} and the switch runs (memory only)');
  }

  // 7. A job POST answered as the engine does ({"job": <id>}) never stands in for the state's job: with the re-read lost, the
  //    page keeps the job it had (here Upload complete), not a number in its place
  { const real = await open(), rid = id => real.doc.getElementById(id);
    const s = D.create('uploaded').state;
    let lose = false;
    real.sandbox.fetch = async(url,options = {})=>{
      if (options.method === 'POST') { lose = true; return {ok:true,json:async()=>({job:9})}; }
      if (lose) { lose = false; throw new Error('Simulated lost state response'); }
      return {ok:true,json:async()=>copyOf(s)};
    };
    await poll(real);
    check(rid('screen-title').textContent === EN.completeTitle,'Upload complete (engine state)');
    real.click('.main-card [data-action="download"]'); await flush();
    check(rid('screen-title').textContent === EN.completeTitle && !real.root.querySelector('.error-title'),'A job POST answered {"job": 9} with the re-read lost: the page keeps the job it had');
  }
  console.log('PASS: 0.3.2 merge review (failed login with a key, Open the page again through the engine, account Retry and Choose account, Back to editor with prepared changes, upload_changed with no save to use, HTTP 409 no_key from /api/account).');
}

// 0.3.3, the GarlicSaves wait (job.garlicJob): while GarlicSaves works on a save job of the running task, its step, a clock and
// one note under the ring, and no Cancel (it would do nothing then); the two demo scenes; engine-shaped state through the
// real transport adapter (memory only, no socket); docs/API.md's section and README.md's scene count.
async function garlicChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const h = createHarness(), D = h.sandbox.SaveDemo, C = h.sandbox.UI_COPY, langs = Object.keys(h.sandbox.UI_LANGUAGES);
  const KEYS = ['gsSend','gsQueued','gsStart','gsFetch','gsDecrypt','gsEncrypt','gsReturn','gsBackup','gsResult','gsClock','gsNoStep','gsUsual','gsBackupSent'];
  const flatten = (v,p = '') => Object.entries(v).flatMap(([k,x]) => typeof x === 'object' ? flatten(x,p + k + '.') : [[p + k,x]]);
  const zhRuns = [...flatten(C.zh),...flatten(C['zh-TW'])].flatMap(([,v])=>v.match(/[\p{Script=Han}]{6,}/gu) || []);
  for (const l of langs) {
    for (const k of KEYS.concat(['scenarios.garlic_slow','scenarios.garlic_backup'])) {
      const get = o => k.split('.').reduce((a,b)=>a?.[b],o), v = get(C[l]);
      check(typeof v === 'string' && v.trim() && (l === 'en' || v !== get(C.en)),`${l}/${k}: there and translated`);
      if (!['zh','zh-TW','ja'].includes(l)) check(!/\p{Script=Han}/u.test(v),`${l}/${k}: no Chinese text`);
      if (l === 'ja') check(!zhRuns.some(p=>v.includes(p)),`ja/${k}: no copied Chinese prose`);
    }
    check(C[l].gsDecrypt.includes('{n}') && C[l].gsDecrypt.includes('{of}') && C[l].gsNoStep.includes('{t}'),`${l}: GarlicSaves wait placeholders kept`);
    check(typeof C[l].garlicWait === 'string' && C[l].garlicWait.length > 0,`${l}: garlicWait (the card's text during a wait-out)`);
  }
  const stepText = H => H.root.querySelector('.gs-step')?.querySelector('span')?.textContent;
  const note = H => H.root.querySelector('.gs-note')?.textContent, clock = H => H.doc.getElementById('gs-clock')?.textContent;
  const quiet = H => H.doc.getElementById('gs-quiet')?.textContent, cancel = H => H.root.querySelector('[data-action="cancel"]');
  for (const l of langs) {
    const T = C[l]; h.language(l);
    for (const id of ['decrypting','encrypting','garlic_slow','garlic_backup']) {
      h.scenario(id);
      check(!h.root.innerHTML.includes('NaN') && !h.root.innerHTML.includes('undefined'),`${l}/${id}: no NaN, no undefined`);
    }
    h.scenario('decrypting');
    check(stepText(h) === T.gsDecrypt.replace('{n}','1').replace('{of}','2') && note(h) === T.gsUsual && clock(h) === '0:09' && quiet(h) === '' && !cancel(h),`${l}/decrypting: save 1 of 2, usual note, 0:09, no quiet line, no Cancel`);
    check(h.root.querySelector('#pct-num') && h.root.querySelector('.gs-line') && h.root.querySelector('.gs-step').attrs.role === 'status' && !h.doc.getElementById('gs-clock').parent.attrs.role,`${l}/decrypting: the ring and the line; only the step is a live region`);
    h.advance(30000);
    check(clock(h) === '0:39' && quiet(h) === T.gsNoStep.replace('{t}','0:32'),`${l}/decrypting: the tick moves the clock and shows no new step (${clock(h)}, ${quiet(h)})`);
    h.scenario('encrypting');
    check(stepText(h) === T.gsFetch && note(h) === T.gsUsual && clock(h) === '0:14' && !cancel(h),`${l}/encrypting: fetching, usual note, 0:14, no Cancel`);
    h.scenario('garlic_slow');
    check(stepText(h) === T.gsFetch && clock(h) === '1:39' && quiet(h) === T.gsNoStep.replace('{t}','1:23') && note(h) === T.gsUsual && !cancel(h),`${l}/garlic_slow: fetching, 1:39, no new step for 1:23`);
    h.scenario('garlic_backup');
    check(stepText(h) === T.gsDecrypt.replace('{n}','1').replace('{of}','2') && note(h) === T.gsBackupSent && clock(h) === '2:20' && quiet(h) === '',`${l}/garlic_backup: 1 of 2, backup sent, 2:20`);
    for (const id of ['downloading','connecting','patching','garlic_wait','account_error','error:download_failed','edit','importing']) {
      h.scenario(id); check(!h.doc.getElementById('gs-line'),`${l}/${id}: no GarlicSaves line`);
    }
    h.scenario('connecting'); check(cancel(h),`${l}/connecting: Cancel stays where a PS5 helper runs`);
  }
  check(h.fetches.length === 0,'GarlicSaves wait demo: zero requests');
  // engine-shaped state through the real transport adapter (memory only)
  const real = createHarness(false); await flush();
  const R = real.sandbox.UI_COPY.en, rid = id => real.doc.getElementById(id), rq = s => real.root.querySelector(s);
  const t0 = 1795400000, copyOf = s => JSON.parse(JSON.stringify(s));
  let server = copyOf(real.sandbox.SaveDemo.create('decrypting').state);
  real.sandbox.fetch = async() => ({ok:true,json:async()=>copyOf(server)});
  const poll = () => real.timeouts.pop().fn();
  server.job.garlicJob = {op:'decrypt',since:t0 - 23.4,step:'send',n:null,of:null,stepSince:t0 - 23.4,backup:null};
  await poll();
  check(stepText(real) === R.gsSend && clock(real) === '0:23' && quiet(real) === '' && !cancel(real),'engine: send, 0:23, no quiet line while sending, no Cancel');
  server.job = {...server.job,hint:'garlic_wait',waitUntil:t0 + 30}; await poll();
  check(stepText(real) === R.garlicWait && rid('garlic-wait') && clock(real) === '0:23','engine: send during a refusal waited out: the card says what the banner says, not "Sending"');
  server.job = {...server.job,hint:null,waitUntil:null}; await poll();
  check(stepText(real) === R.gsSend,'engine: the wait-out over: Sending again');
  rid('gs-line').attrs['data-mark'] = 'kept'; real.advance(5000); await poll();
  check(rid('gs-line')?.attrs['data-mark'] === 'kept' && clock(real) === '0:28','engine: only time passed: not redrawn, the clock still moves');
  const steps = [[{step:'queued',stepSince:t0 - 40},R.gsQueued,R.gsNoStep.replace('{t}','0:45')],[{step:'start',stepSince:t0},R.gsStart,''],[{step:'fetch'},R.gsFetch,''],
    [{step:'work',n:1,of:2},R.gsDecrypt.replace('{n}','1').replace('{of}','2'),''],[{step:'work',n:2,of:2},R.gsDecrypt.replace('{n}','2').replace('{of}','2'),''],
    [{step:'return',n:null,of:null},R.gsReturn,''],[{step:'backup',stepSince:t0 - 90},R.gsBackup,''],[{step:'result',stepSince:t0 - 90},R.gsResult,''],
    [{step:'later'},R.wait,''],[{step:'toString'},R.wait,''],[{step:'work',n:'<b>1</b>',of:2},R.stages.decrypting,''],[{step:'work',n:1.5,of:2},R.stages.decrypting,''],
    [{step:'work',n:3,of:2},R.stages.decrypting,''],[{op:'encrypt',step:'work',n:null,of:null},R.gsEncrypt,'']];
  for (const [p,want,q] of steps) {
    server.job.garlicJob = {...server.job.garlicJob,stepSince:t0 + 5,...p}; await poll();
    check(stepText(real) === want && quiet(real) === q && !real.root.innerHTML.includes('<b>1'),`engine step ${JSON.stringify(p)}: ${stepText(real)} / ${quiet(real)}`);
  }
  server.job.garlicJob = {op:'decrypt',since:t0,step:'fetch',n:null,of:null,stepSince:t0,backup:null};
  for (const [b,key] of [[null,'gsUsual'],['sent','gsBackupSent'],['tried','gsUsual'],['odd','gsUsual']]) {
    server.job.garlicJob = {...server.job.garlicJob,backup:b}; await poll();
    check(rq('.gs-note')?.textContent === R[key],`engine backup ${b}: ${key}`);
  }
  server.job.garlicJob = {...server.job.garlicJob,since:t0 + 3600,stepSince:t0 + 3600}; await poll();
  check(clock(real) === '0:00' && quiet(real) === '','engine: a start in the future (clock set back) shows 0:00, no quiet line');
  server.job.garlicJob = {...server.job.garlicJob,since:'x',stepSince:'y'}; await poll();
  check(clock(real) === '0:00' && quiet(real) === '' && !real.root.innerHTML.includes('NaN'),'engine: values that are not numbers show 0:00');
  server.job.garlicJob = null; await poll();
  check(!rid('gs-line') && cancel(real),'engine: garlicJob null while decrypting (all from the cache): no line, Cancel as before');
  for (const odd of ['odd',[1,2],7]) { server.job.garlicJob = odd; await poll(); check(!rid('gs-line') && cancel(real),`engine: garlicJob ${JSON.stringify(odd)}: ignored`); }
  server.job.garlicJob = {op:'decrypt',since:t0,step:'fetch',n:null,of:null,stepSince:t0,backup:'sent'};
  server.job = {...server.job,status:'error',error:{code:'download_failed',detail:'x'}}; await poll();
  check(!rid('gs-line') && rq('[data-action="recover"]'),'engine: a stale garlicJob on a finished job is not shown');
  server = copyOf(real.sandbox.SaveDemo.create('encrypting').state);
  server.job = {...server.job,id:9,garlicJob:{op:'encrypt',since:t0 - 61,step:'return',n:null,of:null,stepSince:t0 - 1,backup:null}}; await poll();
  check(stepText(real) === R.gsReturn && !cancel(real),`engine: encrypt (patch job) shows the same line (${clock(real)})`);
  check(real.timeouts.length === 1,'GarlicSaves wait: one poll pending at a time');
  // docs/API.md: the section's place and contents (the stage and error backtick rules are checked in main), README.md's count
  const api = fs.readFileSync(path.join(here,'../docs/API.md'),'utf8');
  const at = api.indexOf('## job.garlicJob'), sec = api.slice(at, api.indexOf('## job.stage'));
  check(at > api.indexOf('## POST') && at < api.indexOf('## job.stage'),'API.md: the job.garlicJob section sits before ## job.stage');
  for (const v of ['op','since','step','stepSince','backup','decrypt','encrypt','send','queued','start','fetch','work','return','result','sent']) check(sec.includes('`' + v + '`'),`API.md documents ${v}`);
  for (const w of ['logs\\unlocks.log','result not fetched','slow line','job left','refused','no answer']) check(sec.includes(w),`API.md section names ${w}`);
  check(api.split('## job.stage')[0].includes('"garlicJob": {"op": "decrypt"'),'API.md: the GET /api/state example shows job.garlicJob');
  check(api.split('## job.garlicJob').length === 2 && api.split('"garlicJob"').length === 2,'API.md: the section and the state line once each');
  const readme = fs.readFileSync(path.join(here,'README.md'),'utf8');
  check(readme.includes(`涵盖 ${D.scenarios.length} 个场景`) && readme.includes(`检查 ${D.scenarios.length} 个场景`) && readme.includes('GarlicSaves 等待的两个场景'),`README.md: ${D.scenarios.length} scenes, the two GarlicSaves wait scenes named`);
  console.log('PASS: 0.3.3 GarlicSaves wait (job.garlicJob: step, clock, note, Cancel hidden, two scenes, engine-shaped state, API.md, README.md).');
}

// 0.4.0 catalog (notes\contract-0.4.0.md): the Vehicles tab (phone list beside the Garage copies), Weapons with parts and
// finishes, Clothing by name, saved Outfits, Tattoos; picture credits, trial badges and locks, the phone room, search,
// the basket and Review, Test mode, About & credits, the Done-page hint; the static page rules for catalog.css; and the
// real transport (memory only): the catalog is read on a tab click, never at startup, and the picks ride on the changes.
// 0.7.3: Save Garage's attribution line (NOTICE-SaveGarage, additional term 1), exactly as its terms require
const SG_LINE = 'Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)';
async function catalogChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const D = createHarness().sandbox.SaveDemo, EN = createHarness().sandbox.UI_COPY.en;
  // static rules: the new stylesheet is linked, and like styles.css it holds no web address, url( or @import; the credit
  // label rule is at least 11px and no rule (media queries included) hides, dims or re-cases it
  { const html = fs.readFileSync(path.join(here,'index.html'),'utf8'), css = fs.readFileSync(path.join(here,'catalog.css'),'utf8'), styles = fs.readFileSync(path.join(here,'styles.css'),'utf8');
    // 2026-12-10: the fonts of Weapons, Clothing and Outfits: one small file in ui/fonts that names only the files beside it
    { const f = fs.readFileSync(path.join(__dirname,'fonts','fonts.css'),'utf8').replace(/\/\*[\s\S]*?\*\//g,''), urls = [...f.matchAll(/url\(([^)]*)\)/g)].map(m=>m[1].replace(/["']/g,''));
      check(/<link rel="stylesheet" href="fonts\/fonts\.css">/.test(html) && urls.length === 3 && urls.every(u=>/^[a-z-]+\.woff2$/.test(u) && fs.readFileSync(path.join(__dirname,'fonts',u)).subarray(0,4).toString('latin1') === 'wOF2') && !/https?:|@import|data:/i.test(f) && ['Archivo-OFL.txt','Onest-OFL.txt'].every(x=>/SIL OPEN FONT LICENSE/i.test(fs.readFileSync(path.join(__dirname,'fonts',x),'utf8'))),
        'fonts/fonts.css: three woff2 files of this folder, no web address, both licences beside them'); }
    check(/<link rel="stylesheet" href="catalog\.css">/.test(html) && html.indexOf('catalog.css') > html.indexOf('styles.css'),'index.html loads catalog.css after styles.css');
    check(!/http|url\(|@import/i.test(css),'catalog.css: no web address, url( or @import');
    const rules = [...(css + styles).replace(/\/\*[\s\S]*?\*\//g,'').matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(m=>[m[1].trim(),m[2]]);
    // 2026-12-03, the owner: no source label on the pictures (the sources are named in About & credits)
    check(rules.length > 0,'catalog.css and styles.css parse into rules'); }
  const app = fs.readFileSync(path.join(here,'app.js'),'utf8');
  check(!/class="pic-credit"/.test(app),'no picture draws a source label (owner, 2026-12-03: the sources are in About & credits)');
  check((app.match(/<image href=/g) || []).length === 3 && /function picBox\(/.test(app) && /const ptImg = f => PT_FILES\.has\(f\)/.test(app),'one function (picBox) writes every picture; the brand mark and ptImg (the two dyln paintings and, since 2026-12-11, the Play as Mandy picture) are the only other images');
  check((app.match(/PT_FILES = new Set\(\[([^\]]*)\]\)/) || [])[1] === "'dyln-lucia.webp','dyln-jason.webp','playas-mandy.webp'" && (app.match(/ptImg\('/g) || []).length === 2 && (app.match(/ptImg\(/g) || []).length === 5 && (app.match(/ptImg\(f\.pic\)/g) || []).length === 1 && (app.match(/\bpic:'/g) || []).length === 1 && (app.match(/playas-mandy\.webp/g) || []).length === 2 && app.includes("{id:'playas',name:'Play as Mandy',icon:'user',pic:'playas-mandy.webp',kinds:['playas'],trial:true}"),'ptImg shows only the two dyln paintings (owner got the artist’s permission 2026-12-05; credit in About & credits) and, on its own card alone, the Play as Mandy picture (2026-12-11: the owner’s own photo of his game)');
  check(/by dyln \(@houseofdyln\)/.test(app),'About & credits names dyln for the Lucia and Jason paintings');
  check(app.includes("const FACES = ['dyln-lucia.webp','dyln-jason.webp'];") && app.includes('const face = n => FACES[n] ? `<span class="who-face" aria-hidden="true">${ptImg(FACES[n])}</span>` : ' + "'';") && ['aria-pressed="${cur === n}">${face(n)}${esc(WHO[n])} <small>','aria-pressed="${armory.who === n}">${face(n)}${esc(WHO[n] ||','data-action="wardWho" data-who="${w}" aria-pressed="${w === n}">${face(w)}${esc(WHO[w])} <small>','data-action="outfitWho" data-who="${w}" aria-pressed="${w === n}">${face(w)}${esc(WHO[w])} <small>','<div class="gh-who">${face(n)}<span><h3 class="gh-name">${esc(WHO[n])}</h3>'].every(x=>app.includes(x)),'a small Lucia / Jason face (the dyln paintings, through ptImg) sits next to every Lucia / Jason switch (owner, 2026-12-05)');
  check(!/role=\\?"switch/.test(app) && !/\bcust[o]mers?\b/i.test(app + fs.readFileSync(path.join(here,'locales.js'),'utf8')),'no switch role; the word is user');
  const h = createHarness();
  const q = s => h.root.querySelector(s), qa = s => h.root.querySelectorAll(s);
  const pane = id => q('#pane-' + id), label = el => deep(el).replace(/\s+/g,' ').trim(), inside = (id, sel) => h.doc.getElementById(id)?.querySelector(sel) || null, allIn = (id, sel) => h.doc.getElementById(id)?.querySelectorAll(sel) || [];
  const hrefOk = el => /^pic\/(v|w|g)\/[a-z0-9_]{1,48}\.webp\?v=[0-9a-f]{8}$/.test(el.attrs.href || '');   // g: clothes (2026-12-04)
  const picsAgree = () => { const imgs = qa('image').filter(i=>(i.attrs.href || '').startsWith('pic/')); return qa('.pic-credit').length === 0 && imgs.every(hrefOk) && qa('.pic-box').every(b=>b.querySelectorAll('image').length <= 1 && (b.querySelectorAll('image').length === 1) !== !!b.querySelector('.pic-none') && (b.querySelectorAll('image').length === 1) !== !!b.querySelector('.ph')); };   // 0.5.1: the drawn icon only without a picture
  // every scene, every language: pictures and credits pair up, URLs are the engine's /pic route, nothing says undefined
  for (const lang of ['en','de','ja','ru']) { h.language(lang);
    for (const id of ['vehicles','vehicles_full','weapon_kit','outfit_presets','clothing_names','catalog_error','user_locked','test_mode','test_mode_tool','about','done_phone']) {
      h.scenario(id);
      check(picsAgree(),`${lang}/${id}: no source labels; each picture box holds one picture or says "No picture yet"`);
      check(!/undefined|NaN|\[object/.test(h.root.innerHTML),`${lang}/${id}: no undefined, NaN or object text`);
      // 0.7.3: Save Garage's additional terms 1 and 2 (NOTICE-SaveGarage) need its exact line, link included, in About & credits
      // and the footer; that one line is the only web address allowed
      check(!/http/i.test(deep(q('.main-card')).split(SG_LINE).join('')),`${lang}/${id}: no web address in the page but the Save Garage line`);
      // 2026-12-10, the owner's decision: the front page (the footer) carries no Save Garage line any more; About & credits
      // keeps the line, the modified-version note and the copyright (the next check), and is in the menu on every page
      // confirmed by the owner again on 2026-12-10
      check(!/Save Garage|NotHGM/.test(deep(q('.footer'))) && deep(q('.footer')).trim().length > 0,`${lang}/${id}: the footer carries no Save Garage line (it stays in About & credits)`);
      if (id === 'about') check(deep(q('.main-card')).split(SG_LINE).length === 2 && /not the official Save Garage, and NotHGM does not make, check or support it/.test(deep(q('.main-card'))) && /Copyright \(C\) 2026 NotHGM/.test(deep(q('.main-card'))),`${lang}/about: the Save Garage line once, its copyright and the modified-version note`);
    } }
  h.language('en');
  // ---- Vehicles (0.8.5; owner 2026-12-09: "Yes, remove them"): one view, no All cars / Garage copies / By place tabs: your
  // Scooter Bros app cars, then your garages. The whole list opens only from Add car (and Swap), by class, with search.
  // The 'vehicles' scene: a user build (trials locked), 18 cars in the list, room 5 (35 rows of 40), akane and avarus picked
  h.scenario('vehicles');
  const sc = () => q('#veh-scooter'), pick = () => q('.sc-pick'), opts = () => pick() ? pick().querySelectorAll('.sc-opt') : [];
  const optNames = () => opts().map(o=>label(o.querySelector('b'))).sort(), opt = id => opts().find(o=>o.attrs['data-id'] === id);
  const openAdd = () => { if (!pick()) h.click('[data-action="scOpen"]'); }, closeAdd = () => { if (pick()) h.click('[data-action="scClose"]'); };
  const scCount = () => `${label(sc().querySelector('.sc-count b'))}/${(deep(sc().querySelector('.sc-count')).match(/\/\s*(\d+)/) || [])[1]}`, addBtn = () => q('[data-action="scOpen"]');   // "37/40"
  const picks = () => label(q('#cat-vehicles').querySelector('.ecat-hint')), reviewText = () => deep(h.doc.getElementById('review-list'));
  const force = (action, data) => { const el = {dataset:{action,...data},disabled:false,closest(){ return el; }}; h.dispatch('click', el); };   // a click the page did not offer
  const hasClass = (el, k) => (el?.attrs.class || '').split(/\s+/).includes(k);
  const freeSpot = () => qa('[data-action="gpSpot"]').find(b=>hasClass(b, 'free'));
  const putInGarage = key => { h.dispatch('click', freeSpot()); const b = q(`[data-action="gpAddPick"][data-key="${key}"]`); if (b) h.click(`[data-action="gpAddPick"][data-key="${key}"]`); else h.click('[data-action="gpAddClose"]'); return !!b; };
  check(q('#cat-vehicles').attrs['aria-selected'] === 'true' && label(q('#cat-vehicles').querySelector('.ecat-name')) === 'Vehicles' && !('hidden' in q('#ecat-pane-vehicles').attrs),'Vehicles: its category open (0.8.5: category tiles in place of the tabs)');
  check(label(q('#cat-tattoos').querySelector('.ecat-name')) === 'Tattoos' && !qa('.ecat-name').some(s=>label(s) === 'Cars'),'Categories: Vehicles (not Cars) and Tattoos');
  check(qa('.ecat-tile .ecat-name').map(label).join('|') === 'Money|Character & Skills|Vehicles|Weapons|Clothing & Outfits|Tattoos|Trophies & Map|Completion' && qa('.ecat-subtab span').map(label).join('|') === 'Clothing|Outfits','0.8.5 categories in order; Clothing and Outfits share one category, as two tabs');
  check(!q('[data-action="vehWay"]') && !q('#veh-phone') && !q('#veh-garage') && !q('#veh-mine') && !q('#veh-grid') && !q('[data-action="seeMine"]') && !q('[data-nv]') && !q('[data-car]') && sc() && !('hidden' in sc().attrs) && sc().querySelector('.sc-phone'),
    '0.8.5 Vehicles: no All cars, Garage copies or By place tabs, no whole list on the page: your Scooter Bros app cars straight away');
  const newRows = () => sc().querySelectorAll('.sc-car').filter(li=>hasClass(li, 'new'));
  { const mods = sc().querySelectorAll('[data-action="studioOpen"].sc-mod').filter(b=>b.attrs['data-own']), newMods = newRows().flatMap(li=>li.querySelectorAll('[data-action="studioOpen"]'));
    check(mods.length > 0 && mods.every(b=>b.attrs['data-own'] && b.attrs['data-id']),'0.8.5 Vehicles: your app cars, each with Modify (Car Studio on that very car)');
    check(newRows().length === 2 && newMods.length === 2 && newMods.every(b=>hasClass(b, 'sc-mod') && b.attrs['data-id'] && !b.attrs['data-own']) && newMods.map(b=>b.attrs['data-id']).sort().join() === 'akane,avarus','0.8.5 Vehicles: the 2 cars being added (Akane, Avarus) come in with Modify, the Car Studio on the new car');
    h.click(`[data-action="studioOpen"][data-own="${mods[0].attrs['data-own']}"]`);
    check(q('.studio[role="dialog"]'),'0.8.5 Modify opens the Car Studio');
    h.click('[data-action="studioClose"]'); }
  check(scCount() === '37/40' && addBtn() && label(addBtn()).includes('3 free'),'Room 5, 2 picked: 37 of 40 in the app after this; Add car says 3 free');
  // Add car (user build): only the cars that can come in: not the owned Emerus, not the picks, no locked trial car
  openAdd();
  check(pick() && optNames().join('|') === "'65 Albany Buccaneer|Principe Alvino V1|Pulsebike",'Add car (user build): Buccaneer, Alvino and Pulsebike: not the owned Emerus, not Akane and Avarus (picked), none of the 12 locked trial cars');
  { const p = opt('pulsebike'); check(p && !p.querySelector('image') && !p.querySelector('.pic-credit') && deep(p).includes(EN.picNone),'Pulsebike: no picture, no label, "No picture yet"'); }
  check(opts().filter(o=>o.attrs['data-id'] !== 'pulsebike').every(o=>o.querySelector('image')) && !pick().querySelector('.pic-credit') && !pick().querySelector('.trial'),'Add car: every car with a picture shows it, no labels on them, no trial car');
  check(pick().querySelectorAll('[data-action="scCls"]').map(b=>b.attrs['data-k']).join('|') === 'all|motorcycle|muscle','Add car: a chip for All and for each class it offers (Motorcycles, Muscle)');
  h.click('[data-action="scCls"][data-k="motorcycle"]');
  check(optNames().join('|') === 'Principe Alvino V1|Pulsebike','Add car: the Motorcycles chip shows the two bikes');
  h.click('[data-action="scCls"][data-k="all"]');
  // the change handler checks the rules itself: a locked trial car and the owned Emerus refuse a forced click
  force('scAdd',{id:'chino'}); force('scAdd',{id:'emerus'});
  check(picks() === 'Picked: 2' && scCount() === '37/40','A forced Add of a locked trial car or of the owned Emerus adds nothing');
  for (const id of ['alvinov1','buccaneer','pulsebike']) { openAdd(); h.click(`[data-action="scAdd"][data-id="${id}"]`); }
  check(scCount() === '40/40' && deep(pick()).includes('Your app is full'),'Three adds fill the app: 40 of 40, Add car says the app is full');
  closeAdd();
  check(!addBtn() && deep(sc().querySelector('.sc-full')).includes('Your app is full (40/40)') && label(q('#cat-vehicles').querySelector('.ecat-hint')).includes('5'),'Full: no Add car, "Your app is full (40/40)"; the category says 5 picked');
  check(newRows().length === 5,'The five new cars show under Coming in');
  { const items = h.doc.getElementById('review-list').querySelectorAll('li').map(deep).join(' ');
    check(items.includes(EN.reviewVehicles) && items.includes('+5') && /Items for Lucia: 5,786 now, new things add 5 \(allowed up to 5,832\)/.test(items),'Review: "Vehicles to the phone list +5" and Lucia\'s Items line'); }
  // a Garage copy put in a free garage spot takes phone room too (the engine adds it first), and Prepare waits while the picks
  // pass the room (0.8.5: the copy is put in from Your garages)
  check(freeSpot() && putInGarage('car:0:19'),'Your garages: a free spot takes a Garage copy (Put a car here)');
  check(/Your picks go past the room by 1/.test(label(q('#cat-error'))) && q('[data-action="patch"]').disabled,'A garage copy after five picks: the picks pass the room by 1 and Prepare waits, saying why');
  check(reviewText().includes('Includes garage copies you ticked: 1'),'The review says the garage copies it counts');
  { const n = qa('[data-action="gpSpot"]').find(b=>b.attrs['data-tok'] === 'new:car:0:19'); if (n) h.dispatch('click', n); h.click('[data-action="gpUnNew"]'); }
  check(!q('#cat-error') && !q('[data-action="patch"]').disabled && scCount() === '40/40','Take it out again: full, Prepare back');
  // the sources: About & credits names every one (no label on the pictures)
  { h.scenario('about'); const a = deep(q('.main-card')); check(['via GTA Wiki','via XenoKing','(c) GTABase.com','via six.mics.dev (Mic Scripts)'].every(l=>a.includes(l)),'About & credits names every picture source: GTA Wiki, XenoKing, GTABase, six.mics.dev'); h.scenario('vehicles'); }
  { // 0.8.5 (owner: "remove all this save cars look trial"): no saved looks on the page, no Save look anywhere
    h.scenario('vehicles');
    check(!q('#looks') && !q('.look-tile') && !q('[data-action="lookSave"]') && !q('[data-action="lookAdd"]') && !q('#look-file') && !/saved looks|Save look/i.test(deep(q('.main-card'))), '0.8.5: Save look and saved looks are gone');
  }
  // Test mode (trials open; room 7 counted in cars, no Items ceiling): akane, chino and dodo picked
  h.scenario('test_mode');
  check(q('.test-banner') && deep(q('.test-banner')).includes(EN.testModeOn),'Test mode on: the banner on the edit page');
  check(deep(sc()).includes('Mammoth Dodo') && deep(sc()).includes("'65 Dundreary Chino"),'Test mode: trial cars picked (Flying Dodo, Chino) come in');
  check(deep(h.doc.getElementById('review-list')).includes(EN.reviewTest) && deep(h.doc.getElementById('review-list')).includes(EN.reviewTrial),'Review: "Test mode" line, trial picks marked "(trial)"');
  openAdd();
  check(opts().length === 14 && opts().filter(o=>o.querySelector('.trial')).length === 10 && opt('comet7')?.querySelector('.trial') && !opt('akane') && !opt('emerus'),'Test mode: Add car offers the 10 trial cars not picked, each with its Trial badge, and the 4 others (not the picks, not the owned Emerus)');
  check(deep(q('[data-action="scCls"][data-k="police"]')).includes('4'),'Police: its own chip with the 4 police vehicles');
  h.click('[data-action="scCls"][data-k="police"]');
  check(optNames().join('|') === "'19 Bravado Buffalo (police slicktop, config 7)|Buckingham Police Maverick|Pegassi Tempesta (police)|Vapid Stanier G2 (police, config 6)",
    "Police: the Tempesta, the Police Maverick and the 2 configurations; the slicktop is offered (only the normal Buffalo is owned: a second car)");
  h.click('[data-action="scCls"][data-k="all"]');
  // search: name, maker, class (English and the current language); words ANDed; '95 keeps its digits; nothing left = nothing
  const search = q('#sc-q'), type = s => { search.value = s; h.dispatch('input',search); }, shown = () => optNames();
  type('GROTTI'); check(shown().join() === "'95 Grotti Cheetah",'Search "GROTTI" finds the \'95 Grotti Cheetah');
  check(q('#sc-q') === search,'Typing repaints the list only: the search box is the same element');
  type("'95"); check(shown().join() === "'95 Grotti Cheetah",'Search "\'95" finds it too');
  type('helicopter'); check(shown().join() === 'Buckingham Police Maverick','Search "helicopter" (class) finds the Police Maverick');
  type('declasse ambulance'); check(shown().join() === 'Declasse Ambulance','Words are ANDed');
  type('zzz'); check(!opts().length && deep(q('#sc-pick-list')).includes(EN.catNone),'Search "zzz": "Nothing matches"');
  type('・・'); check(!opts().length,'A query with no letter or digit matches nothing');
  h.language('de'); { const s = q('#sc-q'); s.value = 'Hubschrauber'; h.dispatch('input',s); check(shown().join() === 'Buckingham Police Maverick','German: "Hubschrauber" finds the Police Maverick'); }
  h.language('ru'); { const s = q('#sc-q'); s.value = 'вертолёт'; h.dispatch('input',s); check(shown().join() === 'Buckingham Police Maverick','Russian: "вертолёт" (Cyrillic) finds the Police Maverick'); }
  h.language('ja'); { const s = q('#sc-q'); s.value = 'ヘリ'; h.dispatch('input',s); check(shown().join() === 'Buckingham Police Maverick','Japanese: "ヘリ" finds the Police Maverick'); }
  h.language('en');
  { const s = q('#sc-q'); s.value = ''; h.dispatch('input',s); }
  // one of each model: a Garage copy put in a garage spot is not offered on the phone list, and a phone pick not in a spot
  closeAdd();
  check(putInGarage('car:0:19'),'Test mode: the Thrax Garage copy put in a free garage spot');
  openAdd(); check(!opt('thrax') && opt('toros'),'The Thrax put in a garage spot is not offered in Add car');
  h.click('[data-action="scAdd"][data-id="cheetah2"]'); closeAdd();
  h.dispatch('click', freeSpot());
  check(q('[data-action="gpAddPick"]') && !q('[data-action="gpAddPick"][data-key="car:0:2"]'),'The Cheetah added to the app is not offered for a garage spot');
  h.click('[data-action="gpAddClose"]');
  // full: the rest are locked, and a forced click adds nothing
  h.scenario('test_mode');
  for (const id of ['avarus','alvinov1','buccaneer','tempesta_police']) { openAdd(); h.click(`[data-action="scAdd"][data-id="${id}"]`); }
  check(scCount() === '40/40' && opts().length > 0 && opts().every(o=>'disabled' in o.attrs),'Test mode: the picks fill the room; the rest are locked');
  { const before = picks(); force('scAdd',{id:'comet7'}); check(picks() === before && scCount() === '40/40','A forced Add on a full app adds nothing'); }
  closeAdd();
  // Tools > Test mode (owner build): one button with aria-pressed, for this PS5 user only
  h.scenario('test_mode_tool');
  check(q('#nav-testmode') && q('#test-toggle').attrs['aria-pressed'] === 'false' && deep(q('.main-card')).includes('Player'),'Tools › Test mode: the button (aria-pressed false) and the PS5 user it applies to');
  h.click('#test-toggle'); check(q('#test-toggle').attrs['aria-pressed'] === 'true' && h.fetches.length === 0,'Test mode switched on (demo: no request)');
  h.click('#test-toggle'); check(q('#test-toggle').attrs['aria-pressed'] === 'false','and off again');
  h.scenario('vehicles'); check(!q('#nav-testmode'),'A user build has no Test mode in Tools');
  // ---- user_locked: nothing released (the first 0.4.0 for users): no phone list, no Outfits tab, no Parts & finish
  h.scenario('user_locked');
  check(!q('[data-action="vehWay"]') && !q('#veh-phone') && pane('vehicles').querySelector('[data-car]'),'Nothing released: Garage copies only, no phone list');
  check(pane('vehicles').querySelectorAll('image').length === 4,'Garage copies still show their photos');
  check(!q('#tab-presets') && !q('[data-action="gunKit"]'),'Nothing released: no Outfits tab, no Parts & finish');
  // ---- Weapons: Lucia's list (5 GTABase photos), owned, not addable, the kit panel (picture + label), trial options locked
  h.scenario('weapon_kit');
  { const im = pane('weapons').querySelectorAll('image'), face = i => /^dyln-(lucia|jason)\.webp$/.test(i.attrs.href || '');
    check(im.filter(i=>!face(i)).length === 6 && im.filter(face).length === 3 && pane('weapons').querySelectorAll('.who-face').length === 3 && !pane('weapons').querySelector('.pic-credit'),'Weapons: 5 pictures, 6 with the kit panel\'s picture (no labels), plus the 3 Lucia / Jason faces'); }
  // 2026-12-10, the owner: the weapons header in order, the filters in three groups
  { const bar = q('#gun-bar'), all = q('#gun-chips').querySelectorAll('[data-action="gunKind"]'), rows = q('#gun-chips').querySelectorAll('.gf-row');
    const st = bar.querySelectorAll('.gh-stat').map(deep), kinds = all.map(b=>b.attrs['data-kind']);
    check(st.length === 2 && st[0].includes(EN.gunStatW) && /\b1\b[\s\S]*\/ 10/.test(st[0]) && st[1].includes(EN.gunStatV),'Weapons header: what she owns, weapons and variants each on a card');
    check(/\bon\b/.test(bar.querySelector('.gh-pick').attrs.class) && deep(bar.querySelector('.gh-pick')).includes('1'),'Weapons header: the picked count, lit while something is picked');
    check(['gunsVariants','gunsAdd','gunsClear'].every(a=>bar.querySelector('[data-action="' + a + '"]')) && bar.querySelectorAll('[data-action="gunsAdd"]').map(b=>b.attrs['data-scope']).join() === 'cat,both','Weapons header: every old button is still there');
    check(kinds[0] === 'all' && new Set(kinds).size === kinds.length && rows.length === 3 && rows.every(r=>r.querySelectorAll('[data-action="gunKind"]').length > 0),'Weapon filters: All, then each kind once under its group');
    const n = b=>Number((deep(b).match(/(\d+)\s*$/) || [])[1]); check(all.slice(1).reduce((s,b)=>s + n(b),0) === n(all[0]),'Weapon filters: the groups together hold every weapon');
    h.click('[data-action="gunKind"][data-kind="melee"]'); check(q('#gun-grid').querySelectorAll('.pic-tile').length === 2 && q('[data-action="gunKind"][data-kind="melee"]').attrs['aria-pressed'] === 'true','Weapon filters: a kind still filters the list');
    h.click('[data-action="gunKind"][data-kind="all"]'); }
  check(q('#kit-panel') && inside('kit-panel','image') && !inside('kit-panel','.pic-credit') && !inside('kit-panel','[data-gw]'),'The kit panel shows the big picture (no second Add box)');
  check(deep(q('#kit-panel')).includes("Pete's KZ-59") && q('[data-finish="2c65966e"]').checked && q('#kit-wear').checked,'The panel holds the picked finish, worn');
  { const s = q('#kp-39adfa62'), opt = s.querySelectorAll('option').find(o=>o.attrs.value === 'af9edac0'); check(opt && opt.disabled && opt.textContent.includes('Trial'),'A part not seen in a game save: listed with Trial, not pickable while trials are closed');
    s.value = 'af9edac0'; h.dispatch('change',s); check(!('selected' in q('#kp-39adfa62').querySelectorAll('option').find(o=>o.attrs.value === 'af9edac0').attrs) && !deep(h.doc.getElementById('review-list')).includes('Parts changed: 2'),'Its change event is refused'); }
  check(pane('weapons').querySelectorAll('.tag').some(t=>label(t) === EN.gunNoAdd),'A weapon the editor cannot add says so');
  { const rpg = pane('weapons').querySelectorAll('.pic-tile').find(t=>deep(t).includes('Hauners H-AT')); check(rpg && !rpg.querySelector('.trial') && !rpg.querySelector('[data-gw]').disabled,"The H-AT has a 'gun' row: today's Add, no Trial badge, while its editor-made stock kit stays a trial for Parts & finish"); }
  { const list = deep(h.doc.getElementById('review-list')); check(list.includes('Weapons for Lucia') && list.includes('Kozlov KZ-59') && list.includes('Parts changed: 1'),'Review: the weapon with its finish and parts'); }
  h.click('[data-action="kitReset"]'); check(!deep(h.doc.getElementById('review-list')).includes('Kozlov KZ-59 (') ,'Back to stock: the kit picks go (a plain Add stays today\'s tick)');
  h.click('[data-action="kitDone"]'); check(!q('#kit-panel'),'Done closes the panel');
  // ---- Saved outfits: Lucia room 2, trials locked, wear one, the main outfit again; Jason has no slot yet
  h.scenario('outfit_presets');
  check(deep(q('#outfit-bar')).includes('Free saved-outfit slots: 1') && q('[data-preset="5"]').checked && q('#ow-0-5').checked,'Saved outfits: Workout picked and worn, 1 slot left');
  check(!q('[data-preset="3"]') && q('.preset-pick .trial'),'A trial outfit shows its badge and has no box (locked)');
  check(q('#owm-0') && !q('#owm-0').checked,'Lucia wears an outfit this editor put in: "Wear the main outfit again" is offered');
  { const b = q('[data-preset="17"]'); b.checked = true; h.dispatch('change',b); check(deep(q('#outfit-bar')).includes(EN.outfitRoomNone),'Two picks fill the 2 free slots'); }
  { const list = deep(h.doc.getElementById('review-list')); check(list.includes('Saved outfits for Lucia') && list.includes('(worn)') && list.includes('+2'),'Review: "Saved outfits for Lucia" with the worn one'); }
  { const m = q('#owm-0'); m.checked = true; h.dispatch('change',m); check(!q('#ow-0-5').checked && deep(h.doc.getElementById('review-list')).includes('Main outfit back on for Lucia'),'Wearing the main outfit again unticks "wear it"; Review says so'); }
  h.click('[data-action="presetWho"][data-who="1"]'); check(deep(q('#pane-presets')).includes(EN.outfitNoSlot.replace(/\{who\}/g,'Jason')) && /Wear it now/.test(EN.outfitNoSlot),'Jason: no slot open yet, and the note says outfits he has can still be worn (Wear it now)');
  { const tiles = qa('.preset-pick'), html = h.root.innerHTML || '';   // 2026-12-05: the owner's own outfit, with his photo
    check(tiles.length && cls(tiles[0]).includes('has-photo') && deep(tiles[0]).includes('Jason Police') && /pic\/o\/jason_police\.webp\?v=/.test(html) && tiles.filter(x=>cls(x).includes('has-photo')).length === 1,
      'Jason Police: first tile, with the photo through picBox (pic/o/jason_police.webp), the only tile with one'); }
  // 2026-12-06 (owner: "put them on Jason ... when i change outfits it will change on him"): a big picture of Jason in
  // the outfit last tapped or ticked (his PS5 photos); naked / underwear-only photos blurred until Show 18+ photos
  { const st = q('#who-stage'), im = q('.who-stage-pic image');
    check(st && deep(q('.who-stage-name')).includes('Hawaiian Shirt, Tank & Pants (a game outfit)') && im && /^pic\/o\/jason_base\.webp\?v=/.test(im.attrs.href || '') && !q('[data-action="lookBase"]') && deep(st).includes('4 outfits so far'),
      'Jason: a big picture of him, in a game outfit first (his base photo); 4 of his outfits have photos (one is our copy of Dirt Bike)'); }
  h.click('.look-btn[data-pic="jason_police"]');
  { const im = q('.who-stage-pic image'), b = q('.look-btn[data-pic="jason_police"]');
    check(deep(q('.who-stage-name')).trim() === 'Jason Police' && im && /^pic\/o\/jason_police\.webp\?v=/.test(im.attrs.href || '') && b && b.attrs['aria-pressed'] === 'true' && deep(b).includes('On Jason') && cls(q('.preset-photo[data-pic="jason_police"]')).includes('look-on') && q('[data-action="lookBase"]'),
      'Tapping an outfit photo puts it on Jason (the big picture changes); the photo says On Jason; Back to Jason shows'); }
  h.click('[data-action="lookBase"]');
  check(deep(q('.who-stage-name')).includes('(a game outfit)') && !q('.look-btn[aria-pressed="true"]') && !q('[data-action="lookBase"]'),'Back to Jason: his game-outfit picture again');
  h.click('[data-action="presetTab"][data-tab="list"]');
  { const ph = q('.preset-photo[data-pic="jason_list_nudist"]'), sw = q('.preset-photo[data-pic="jason_list_swat"]'), b = q('[data-action="lookAdult"]');
    check(q('#who-stage') && ph && cls(ph).includes('pic-adult') && deep(ph).includes('18+') && sw && !cls(sw).includes('pic-adult') && b && deep(b).trim() === 'Show 18+ photos',
      'Game outfit list: Jason’s picture there too; the Nudist photo is blurred (18+), SWAT is not; a Show 18+ photos button'); }
  h.click('.look-btn[data-pic="jason_list_nudist"]');
  check(cls(q('.who-stage-pic')).includes('pic-adult') && deep(q('.who-stage-name')).trim() === 'Nudist' && q('.who-stage-pic .adult-tag'),'An 18+ outfit on Jason: the big picture stays blurred, tagged 18+');
  { const b = q('#nl-1-6'); check(b && 'disabled' in b.attrs,'SWAT cannot be added: Jason’s list is full');
    b.checked = true; h.dispatch('change',b); check(deep(q('.who-stage-name')).trim() === 'Nudist','A refused tick does not change the picture'); }
  h.click('[data-action="lookAdult"]');
  check(!q('.pic-adult') && !q('.adult-tag') && deep(q('[data-action="lookAdult"]')).trim() === 'Hide 18+ photos','Show 18+ photos: nothing blurred; the button now hides them');
  h.click('[data-action="lookAdult"]');
  check(cls(q('.preset-photo[data-pic="jason_list_nudist"]')).includes('pic-adult'),'Hide 18+ photos: blurred again');
  // 2026-12-07 Look book (the owner: "jason body big ... the list in a column ... see whats changing on jason"): Jason
  // big on the left, one list on the right (his save's outfits with photos, then the game's own outfits n / 50)
  { const chips = qa('.mod-chips [data-action="presetTab"]');
    check(chips[0] && chips[0].attrs['data-tab'] === 'book' && deep(chips[0]).includes('Look book'),'Jason: a "Look book" chip, first'); }
  h.click('[data-action="presetTab"][data-tab="book"]');
  { const rows = qa('.lb-row'), im = q('.lb-frame image');
    check(q('.lb') && q('.lb-stage') && rows.length === 10 && im && /^pic\/o\/jason_list_nudist\.webp\?v=/.test(im.attrs.href || '') && deep(q('.lb-now')).includes('Nudist') && cls(q('.lb-frame')).includes('pic-adult'),
      'Look book: the stage keeps the outfit last picked (Nudist, still blurred 18+); 10 outfits in one list');
    check(deep(rows[0]).includes('SWAT') && deep(rows[2]).includes('Dirt Bike') && !deep(rows[2]).includes('garments') && deep(rows[6]).includes('Big Shots Workwear') && deep(rows[6]).includes('17 / 50') && deep(rows[9]).includes('Bathrobe'),
      'Look book: his save outfits first (our copy of a photographed look shows the photo name, Dirt Bike), then the game outfits in the game order, each with its number'); }
  h.click('.lb-pick[data-pic="jason_game_17_big_shots_workwear"]');
  { const im = q('.lb-frame image'), b = q('.lb-pick[data-pic="jason_game_17_big_shots_workwear"]');
    check(im && /^pic\/o\/jason_game_17_big_shots_workwear\.webp\?v=/.test(im.attrs.href || '') && deep(q('.lb-now')).includes('Big Shots Workwear') && b.attrs['aria-pressed'] === 'true' && deep(q('.lb-how')).includes('Wardrobe') && deep(q('.lb-how')).includes('17'),
      'Pick a game outfit: Jason wears it on the stage, the row is marked, and it says where to find it in the game'); }
  check(!q('[data-action="lookBa"]'),'No Before / After buttons (the owner: remove)');
  h.click('[data-action="lookF"][data-f="brands"]');
  check(qa('.lb-row').length === 2 && deep(q('.lb-list')).includes('Stock 305 Fit') && deep(q('.lb-list')).includes('Part of Ultimate Edition'),'Brands chip: only the 2 brand outfits, with the game note');
  h.click('[data-action="lookF"][data-f="save"]');
  check(qa('.lb-row').length === 4 && qa('.lb-add').length === 3 && q('#lb-1-6') && q('#lb-1-6').attrs.disabled !== undefined,'For your save: 4 outfits, the 3 for the game list have Add (disabled: his wardrobe is full)');
  h.click('[data-action="lookF"][data-f="all"]');
  { const box = q('#lb-q'); box.value = 'bath'; h.dispatch('input',box); }
  check(qa('.lb-row').length === 1 && deep(q('.lb-list')).includes('Bathrobe') && deep(q('.lb-count')).includes('1 of 10'),'Search: "bath" finds the Bathrobe only');
  { const box = q('#lb-q'); box.value = ''; h.dispatch('input',box); }
  check(qa('.lb-row').length === 10,'Clearing the search shows all 10 again');
  h.click('[data-action="presetWho"][data-who="0"]');
  check(!q('.lb') && !q('[data-action="presetTab"][data-tab="book"]'),'Lucia: no game outfit photos yet, so no Look book');
  check(q('#pane-presets') && !q('#who-stage') && !q('.look-btn'),'Lucia: no photos yet, so no big picture and no See-on buttons');
  // 2026-12-05 (owner) "Wear it now" on every tile: an outfit Lucia already has is worn alone (no slot used, the count stays)
  h.scenario('outfit_presets');
  check(q('#ow-0-17') && !q('#ow-0-17').checked && !q('[data-preset="3"]') && !q('#ow-0-3'),'Wear it now: an owned outfit has the switch without being picked; a locked trial has none');
  { const b = q('#ow-0-17'); b.checked = true; h.dispatch('change',b); const list = deep(h.doc.getElementById('review-list'));
    check(q('#ow-0-17').checked && !q('#ow-0-5').checked && q('[data-preset="5"]').checked && deep(q('#outfit-bar')).includes('Free saved-outfit slots: 1') && list.includes('Crop top and cargo pants (worn)') && list.includes('Workout') && !list.includes('Workout (worn)'),'Wear it now: the owned outfit is worn (one per character), Workout stays picked, no slot used, Review says so'); }
  { const b = q('#ow-0-17'); b.checked = false; h.dispatch('change',b); check(!q('#ow-0-17').checked && !deep(h.doc.getElementById('review-list')).includes('Crop top and cargo pants'),'Wear it now off again: it leaves the Review'); }
  { const b = q('#ow-0-17'); b.checked = true; h.dispatch('change',b); const m = q('#owm-0'); m.checked = true; h.dispatch('change',m); check(!q('#ow-0-17').checked,'Wearing the main outfit again unticks Wear it now'); }
  // 2026-12-05 outfit replace (Trial): all safe slots full; outfits the editor added can be unticked to make room
  h.scenario('outfit_replace');
  { const rl = () => deep(h.doc.getElementById('review-list'));
    check(q('[data-preset="5"]').checked && deep(q('#outfit-bar')).includes(EN.outfitFreed.replace('{n}','1')) && rl().includes(EN.reviewDropped.replace('{who}','Lucia')) && rl().includes('Bikini'),'Replace: Workout picked, Bikini removed to make room, Review says so');
    check(!q('#od-0-0'),'The worn outfit has no remove box while nothing else is worn');
    h.click('[data-action="presetTab"][data-tab="uncensored"]');
    const bik = q('#od-0-7'), gs = q('#od-0-12');
    check(bik && !bik.checked && gs && gs.checked && /dropped/.test(cls(bik.closest ? bik.closest('.preset-pick') : q('.preset-pick.dropped'))),'Uncensored tab: Bikini unticked (removed), G-string still kept');
    check(deep(q('#pane-presets')).includes(EN.outfitSaved),'G-string shows "In your Outfits list"');
    bik.checked = true; h.dispatch('change',bik); check(!q('#od-0-7').checked,'Ticking Bikini again with no room is refused (the box stays off)');
    h.click('[data-action="presetTab"][data-tab="normal"]');
    { const b = q('[data-preset="6"]'); if (b) { b.checked = true; h.dispatch('change',b); } }
    h.click('[data-action="presetTab"][data-tab="uncensored"]');
    check(!q('#od-0-12')?.checked || !q('[data-preset="6"]'),'A third pick when full: G-string makes room too (or the trial is locked)');
    h.click('[data-action="presetTab"][data-tab="normal"]');
    { const w = q('#ow-0-5'); w.checked = true; h.dispatch('change',w); }
    h.click('[data-action="presetTab"][data-tab="uncensored"]');
    { const nk = q('#od-0-0'); check(nk && nk.checked,'Workout set to Wear it now: the worn outfit can be removed now');
      nk.checked = false; h.dispatch('change',nk); check(!q('#od-0-0').checked && rl().includes('+18 Lucia Full Body'),'The worn outfit unticked: it is in the Review as removed'); }
    h.click('[data-action="presetTab"][data-tab="normal"]');
    { const w = q('#ow-0-5'); w.checked = false; h.dispatch('change',w); }
    check(!rl().includes('+18 Lucia Full Body'),'Wear it now off: the worn outfit is kept again');
    h.click('[data-action="presetsClear"]'); check(!rl().includes('Bikini'),'Clear: nothing removed any more');
  }
  // 2026-12-05 (owner): Max everything fills in literally everything: money as he said, all clothes and outfits of both, phone cars
  h.scenario('edit');
  { const mx = q('[data-action="maxEverything"]'); h.click('[data-action="maxEverything"]');
    for (let k = 0; k < 12; k++) await new Promise(r=>setImmediate(r));
    const rl = deep(h.doc.getElementById('review-list')), all = h.root.innerHTML || '';
    check(mx && /BuckMe Checking[^→]*→\s*999,999,999/.test(rl) && (!/Savings/.test(rl) || rl.includes('2,000,000')) && /Cash[^→]*→\s*20,000/.test(rl),'Max everything: BuckMe Checking 999,999,999, Savings 2,000,000, Cash 20,000');
    check(rl.includes('New clothes for Lucia') && rl.includes('New clothes for Jason') && /Lucia’s wardrobe/.test(rl) && /Jason’s wardrobe/.test(rl),'Max everything: all clothes for Lucia and Jason');
    check(rl.includes('Vehicles to the phone list'),'Max everything: phone list cars');
    check(rl.includes('Saved outfits for Lucia'),'Max everything: outfits for Lucia ticked without opening the Outfits tab');
  }
  // 2026-12-05 (owner): "All clothing" alone ticks every piece and outfit of both, without opening the tabs
  h.scenario('edit');
  { const sel = '[data-action="toggleFeature"][data-feature="wardrobe"]', f = q(sel);
    if (f && f.attrs['aria-pressed'] === 'true') h.click(sel);
    h.click(sel); for (let k = 0; k < 12; k++) await new Promise(r=>setImmediate(r));
    const rl = deep(h.doc.getElementById('review-list'));
    check(f && rl.includes('New clothes for Lucia') && rl.includes('New clothes for Jason') && rl.includes('Saved outfits for Lucia'),'All clothing: every piece and outfit of Lucia and Jason ticked');
    h.click(sel); for (let k = 0; k < 4; k++) await new Promise(r=>setImmediate(r));
    const r2 = deep(h.doc.getElementById('review-list'));
    check(!r2.includes('New clothes for Lucia') && !r2.includes('Saved outfits for Lucia'),'All clothing off: those picks go again');
  }
  // the main outfit is offered only while the engine's outfitwear row says an outfit this editor put in is worn (value 1)
  h.scenario('edit'); h.click('[data-action="unlockTab"][data-tab="presets"]'); h.click('[data-action="presetTab"][data-tab="normal"]');
  check(q('#outfit-bar') && !q('#owm-0'),'outfitwear 0: no "Wear the main outfit again"');
  h.dispatch('change',{id:'',dataset:{wearmain:'0'},checked:true});
  check(!deep(h.doc.getElementById('review-list')).includes('Main outfit back on'),'A forced change event cannot wear the main outfit again while the row says 0');
  // Test mode (trials open): five outfits can be picked, the room is 2; a third pick is refused, even by a forced event
  h.scenario('test_mode'); h.click('[data-action="unlockTab"][data-tab="presets"]'); h.click('[data-action="presetTab"][data-tab="normal"]');
  for (const i of [3,5,6]) { const b = q(`[data-preset="${i}"]`); if (b) { b.checked = true; h.dispatch('change',b); } }
  { const boxes = qa('[data-preset]'), on = boxes.filter(b=>b.checked);
    check(boxes.length === 5 && on.length === 2 && boxes.filter(b=>!b.checked).every(b=>b.disabled),'Test mode: two picks fill the 2 free slots, the other outfits are locked');
    const b = q('[data-preset="6"]'); delete b.attrs.disabled; b.checked = true; h.dispatch('change',b);
    check(qa('[data-preset]').filter(x=>x.checked).length === 2,'A forced third pick past the room is refused'); }
  // ---- Clothing by name: type rows, search, Add all, the 0.3.x pick below first and the new garments from first on
  h.scenario('clothing_names');
  check(qa('.type-row').length > 3 && allIn('ward-chips','.car-chip').length > 3,'Clothing: one row per type, group chips');
  { const s = q('#ward-search'); s.value = 'sneakers'; h.dispatch('input',s); check(qa('.type-row').length === 1 && q('#ward-search') === s,'Search "sneakers": one type row; the box stays'); }
  // 2026-12-10: a card per garment (five sneakers styles), its picture through picBox, all its colours as dots
  { const cards = qa('.wd-card'), hrefs = cards.map(c=>c.querySelector('.wd-pic image')?.attrs.href || '');
    check(cards.length === 5 && [1,2,3,4,5].every(k=>hrefs.some(x=>new RegExp(`^pic/g/shoessneakers_fr1_00${k}\\.webp`).test(x))), 'Clothing: five garment cards, each with its own style picture through picBox (pic/g/<stem>.webp)', hrefs);
    check(cards.every(c=>c.querySelector('image') && !c.querySelector('.ph')), 'Clothing: no shirt icon under a clothes picture (0.5.1, they are cut-outs)');
    const w = D.wardrobe(0, D.create('clothing_names').state).filter(x=>x.name === 'Sneakers'), dots = qa('.wd-dot');
    check(dots.length === w.length && w.every(x=>qa(`#wp-0-${x.i}`).length === 1) && dots.every(d=>d.querySelector('input').attrs.type === 'checkbox' && /^(Add|Already owned): Sneakers No\. \d, \S/.test(d.querySelector('input').attrs['aria-label'])), 'Every colour is one real checkbox whose spoken name holds the garment and the colour');
    check(w.every(x=>{ const b = q(`#wp-0-${x.i}`); return x.owned ? b.checked && 'disabled' in b.attrs : !!b.checked === cls(dots.find(d=>d.querySelector(`#wp-0-${x.i}`))).includes('on'); }) && w.some(x=>x.owned), 'Owned colours are ticked and fixed; only picked ones carry the ring');
    const plain = w.filter(x=>!x.rgb), dotOf = x => dots.find(d=>d.querySelector(`#wp-0-${x.i}`));
    check(plain.length === 1 && cls(dotOf(plain[0])).includes('plain') && !dotOf(plain[0]).attrs.style && w.filter(x=>x.rgb).every(x=>dotOf(x).attrs.style === `--sw:${x.rgb}`), 'A dot shows the colour the data gives; without one it is neutral, never an invented colour');
    const c0 = cards[0], g0 = w.filter(x=>x.style === 1); check(deep(c0.querySelector('.wd-nm')).trim() === 'Sneakers No. 1' && deep(c0.querySelector('.wd-n')).includes('4 colours') && deep(c0.querySelector('.wd-n')).includes(`${g0.filter(x=>x.owned).length} owned`) && deep(c0.querySelector('.wd-cur')).trim() === g0.filter(x=>q(`#wp-0-${x.i}`).checked && !x.owned).pop().colourName, 'A card: the name, the shown colour by name, how many colours and how many owned', deep(c0)); }
  { // the category button adds exactly what the row's button adds (the only kind found): no story piece, no watch, no locked one
    const w = D.wardrobe(0, D.create('clothing_names').state), got = () => w.filter(x=>x.name === 'Sneakers' && !x.owned && q(`#wp-0-${x.i}`)?.checked).map(x=>x.i), want = w.filter(x=>x.name === 'Sneakers' && !x.owned && !x.story && !x.watch && !x.locked).map(x=>x.i), was = got();
    check(deep(q('[data-action="wardGroupAdd"]')).includes('Add all found') && deep(q('[data-action="wardGroupAdd"]')).includes(String(want.length - was.length)),'Search: the button says "Add all found" and how many');
    h.click('[data-action="wardGroupAdd"]'); check(JSON.stringify(got()) === JSON.stringify(want),'Add all found: every open piece shown, story pieces, watches and locked ones left out',got());
    const also = w.filter(x=>x.name !== 'Sneakers' && !x.owned).length, sel = +((/(\d[\d,]*)\s*$/.exec(deep(q('.wd-picked'))) || [])[1] || 0);
    check(also > 0 && sel < also,'and nothing that the search does not show');
    h.click('[data-action="wardRowClear"]'); for (const i of was) { const b = q(`#wp-0-${i}`); b.checked = true; h.dispatch('change',b); }
    check(JSON.stringify(got()) === JSON.stringify(was),'(the picks back as they were)'); }
  h.click('[data-action="wardRowAdd"]');
  { const st = D.create('clothing_names').state, row = n => st.slots[0].items.find(i=>i.kind === 'wardrobe' && i.inv === n), w = D.wardrobe(0, st), sneak = w.filter(x=>x.name === 'Sneakers' && !x.owned && !x.story && !x.watch).length;
    // 0.6.5: "Add all" leaves out story pieces (owning one early can stop a mission) and hideout watches
    const held = w.filter(x=>x.name === 'Sneakers' && !x.owned && (x.story || x.watch)).length;
    check(held > 0 && h.root.querySelector(`[data-money="wardrobe:0:0"]`).value === (row(0).value + sneak).toLocaleString('en-US'),'Add all: the wardrobe row counts the picks below first (value + picks), story pieces and watches left out'); }
  { const list = deep(h.doc.getElementById('review-list')); check(list.includes('New clothes for Lucia') && list.includes('+2'),'The 2 new garments (from first on) go as their own change'); }
  // 2026-12-04 Trial: a clothing code typed into the search is looked up; a code no list has can be added by hand
  { const s = q('#ward-search'); s.value = 'A6E45AC6'; h.dispatch('input',s); await flush(); await flush();
    const card = q('.code-card'), sel = q('#ward-code-slot');
    check(!!card && deep(card).includes('Trial') && !!sel && sel.value === '671df70d','Code search: a known code shows a card with Trial and the suggested slot picked');
    const pk = () => +((/(\d+)\s*$/.exec(q('#unlocks-picked') ? deep(q('#unlocks-picked')) : '') || [])[1] || 0), pk0 = pk();
    h.click('[data-action="wardCodeAdd"]');
    check(deep(h.doc.getElementById('review-list')).includes('1 by code') && !!q('.code-chip'),'Add code: the review counts it "by code", a chip shows it');
    check(pk() === pk0 + 1,'Add code: the Picked line counts it (one more)', pk0 + ' -> ' + pk());
    h.click('[data-action="wardCodeDel"]');
    check(!q('.code-chip') && !deep(h.doc.getElementById('review-list')).includes('by code'),'The x takes the code back out');
    s.value = ''; h.dispatch('input',s); }
  // 2026-12-05 Trial (owner): "Wear it now" on a single piece: one per body slot; a piece not owned is added too
  { const s = q('#ward-search'); s.value = 'crop top'; h.dispatch('input',s); h.click('[data-action="wardRowOpen"]');
    const top = D.wardrobe(0, D.create('clothing_names').state).filter(x=>x.name === 'Crop top'), worn = top.find(x=>x.worn), a = top.find(x=>!x.worn && !x.owned), b = top.find(x=>!x.worn && x.owned);
    check(!!worn && !q(`#pw-0-${worn.i}`) && !!q(`#pw-0-${a.i}`) && !!q(`#pw-0-${b.i}`) && deep(q('.type-pieces')).includes('Worn now'),'Wear it now: every piece but the worn one has the switch; the worn one says "Worn now"');
    let x = q(`#pw-0-${a.i}`); x.checked = true; h.dispatch('change',x);
    const rv = () => deep(h.doc.getElementById('review-list'));
    check(q(`#pw-0-${a.i}`).checked && q(`#wp-0-${a.i}`).checked && rv().includes(`Crop top · Style ${a.style} · colour ${a.colour} (worn)`),'Wear it now: a piece not owned is added and worn; Review says "(worn)"');
    x = q(`#pw-0-${b.i}`); x.checked = true; h.dispatch('change',x);
    check(q(`#pw-0-${b.i}`).checked && !q(`#pw-0-${a.i}`).checked && q(`#wp-0-${a.i}`).checked && rv().includes(`Style ${b.style} · colour ${b.colour} (worn)`) && !rv().includes(`Style ${a.style} · colour ${a.colour} (worn)`),'One piece per body slot: the second top replaces the first (the first stays added)');
    x = q(`#pw-0-${b.i}`); x.checked = false; h.dispatch('change',x);
    check(!qa('[data-wearpiece]').some(y=>y.checked) && !rv().includes('(worn)'),'Untick: nothing is worn now');
    x = q(`#pw-0-${a.i}`); x.checked = true; h.dispatch('change',x); x = q(`#wp-0-${a.i}`); x.checked = false; h.dispatch('change',x);
    check(!q(`#pw-0-${a.i}`).checked && !rv().includes('(worn)'),'Taking a piece back out also stops wearing it');
    s.value = ''; h.dispatch('input',s); }
  h.click('[data-action="resetAll"]');
  check(!deep(h.doc.getElementById('review-list')).includes('New clothes') && h.root.querySelector('[data-money="wardrobe:0:0"]').value === '58','Undo all empties every basket, clothing included');
  check(!q('#unlocks-picked') && !qa('[data-ward]').some(b=>b.checked && !b.disabled) && !qa('.type-row').some(r=>cls(r).includes('on')),'Undo all: no piece stays picked');
  // 2026-12-10: categories, "Add all in this category", a search that shows part of a kind, the shown colour, the list
  { h.scenario('clothing_names'); h.click('[data-action="wardClear"]');
    const w = D.wardrobe(0, D.create('clothing_names').state), first = 2060, bulk = x => !x.owned && !x.story && !x.watch && !x.locked && !x.dropped;
    const cats = allIn('ward-chips','.wd-cat'); check(cats[0].attrs['data-group'] === 'all' && cats.every(c=>c.querySelector('.ico') && /\d/.test(deep(c.querySelector('small')))) && cats.filter(c=>c.attrs['aria-pressed'] === 'true').length === 1,'Categories: All first, an icon and a count each, one pressed');
    h.click('.wd-cat[data-group="shoes"]');
    check(qa('.type-row').every(r=>/Sneakers|Flip-flops/.test(deep(r.querySelector('.type-name')))) && deep(q('[data-action="wardGroupAdd"]')).includes('Add all in this category'),'A category shows its own kinds only');
    h.click('[data-action="wardGroupAdd"]');
    // this scene keeps trials closed (policy), so its trial shoes stay out; the same with trials open is checked below
    const want = w.filter(x=>x.group === 'shoes' && bulk(x) && !x.trial), ticked = () => w.filter(x=>!x.owned && q(`#wp-0-${x.i}`)?.checked).map(x=>x.i);
    check(JSON.stringify(ticked()) === JSON.stringify(want.map(x=>x.i)) && w.some(x=>x.group === 'shoes' && x.trial && !x.owned) && w.filter(x=>x.group === 'shoes' && !x.owned && (x.story || x.watch || x.locked)).length > 0,'Add all in this category: the bulk rule, so story pieces, watches and locked ones stay out', [ticked(), want]);
    h.click('.wd-cat[data-group="all"]'); h.click('.wd-cat[data-group="tops"]'); check(!ticked().length,'No piece of another category was picked');
    h.click('[data-action="wardClear"]');
    { const s = q('#ward-search'); s.value = 'sneakers no. 2'; h.dispatch('input',s);
      check(qa('.type-row').length === 1 && qa('.wd-card').length === 1 && !q('[data-action="wardRowAdd"]') && q('[data-action="wardGroupAdd"]'),'A search for one garment shows its card only, and no "Add all" that would add hidden ones');
      h.click('[data-action="wardGroupAdd"]'); const two = w.filter(x=>x.name === 'Sneakers' && x.style === 2 && bulk(x)).map(x=>x.i); s.value = 'sneakers'; h.dispatch('input',s);
      check(two.length && JSON.stringify(ticked()) === JSON.stringify(two),'Add all found: only that garment’s colours');
      // a colour in the search: only the pieces of that colour go in, and the count says so; the row has no "Add all" then
      h.click('[data-action="wardClear"]'); s.value = 'sneakers white'; h.dispatch('input',s);
      const white = w.filter(x=>x.name === 'Sneakers' && /white/i.test(x.colourName) && bulk(x)).map(x=>x.i), n0 = +/(\d+)\s*$/.exec(deep(q('[data-action="wardGroupAdd"]')))[1];
      check(white.length > 0 && white.length < w.filter(x=>x.name === 'Sneakers' && bulk(x)).length && n0 === white.length && !q('[data-action="wardRowAdd"]'),'Search "sneakers white": the button counts the white ones only', [n0, white]);
      h.click('[data-action="wardGroupAdd"]'); s.value = 'sneakers'; h.dispatch('input',s); check(JSON.stringify(ticked()) === JSON.stringify(white),'Add all found: exactly the pieces that fit the search', ticked()); h.click('[data-action="wardClear"]');
      const x = w.find(y=>y.name === 'Sneakers' && y.style === 3 && bulk(y) && y.colour > 1), card = () => qa('.wd-card').find(c=>c.querySelector(`#wp-0-${x.i}`)); const b = q(`#wp-0-${x.i}`); b.checked = true; h.dispatch('change',b);
      check(deep(card().querySelector('.wd-cur')).includes(x.colourName) && cls(card()).includes('on') && card().querySelector(`#pw-0-${x.i}`),'A picked colour is the one the card shows and names, with "Wear it now"');
      const o = w.find(y=>y.name === 'Sneakers' && y.owned && y.style !== 1), oc = () => qa('.wd-card').find(c=>c.querySelector(`#wp-0-${o.i}`)), od = () => oc().querySelectorAll('.wd-dot').find(d=>d.querySelector(`#wp-0-${o.i}`)); const before = ticked();
      h.dispatch('click',od()); check(deep(oc().querySelector('.wd-cur')).includes(o.colourName) && JSON.stringify(before) === JSON.stringify(ticked()),'Tapping an owned colour only shows it: no pick changes');
      h.click('[data-action="wardRowOpen"]'); check(new Set(qa('.piece-line [data-ward]').map(x=>x.attrs['aria-label'])).size === qa('.piece-line').length,'In the list every box has its own spoken name'); check(!q('.wd-card') && qa('.piece-line').length === w.filter(y=>y.name === 'Sneakers').length && w.filter(y=>y.name === 'Sneakers').every(y=>qa(`#wp-0-${y.i}`).length === 1),'The list button: every piece as a line, each box once');
      h.click('[data-action="wardRowOpen"]'); check(qa('.wd-card').length === 5,'and back to the cards'); s.value = ''; h.dispatch('input',s); }
    check(!q('.sg-credit') && !deep(q('.wd')).includes('NotHGM') && !h.root.querySelectorAll('image').some(x=>/pic\/sg\//.test(x.attrs.href || x.attrs['data-sg'] || '')),'Credits are in About and on GitHub (the owner, 2026-12-10), not on the page; a build without his pictures asks for none');
    h.click('[data-action="resetAll"]'); }
  // his pictures (state.sgPics, the owner build): the square picture of the shown piece, one that is missing falls back
  { const r = createHarness(false); await flush();
    const server = JSON.parse(JSON.stringify(D.create('clothing_names').state)); server.sgPics = true;
    r.sandbox.fetch = async(url, options = {}) => { if (options.method === 'POST') { const body = JSON.parse(options.body || '{}');
        return {ok:true,json:async()=>url === '/api/wardrobe_list' ? {items:JSON.parse(JSON.stringify(D.wardrobe(body.inv, server)))} : url === '/api/catalog' ? JSON.parse(JSON.stringify(D.catalog(body.kind,body.inv,'clothing_names',server.policy))) : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))}; };
    await r.timeouts.pop().fn(); await flush(); r.click('[data-action="unlockTab"][data-tab="wardrobe"]'); for (let k = 0; k < 4; k++) await flush();
    { const s = r.root.querySelector('#ward-search'); s.value = 'sneakers'; r.dispatch('input',s); }
    const w = D.wardrobe(0, server).filter(x=>x.name === 'Sneakers'), im = () => r.root.querySelector('.wd-card').querySelector('image'), a = w.find(x=>x.style === 1 && !x.owned && !x.story && !x.watch && !x.locked && !x.trial);
    check(im().attrs.href === `pic/sg/lucia/${a.item}.webp` && !r.root.querySelector('.sg-credit') && !/savegarage\.dev/.test(JSON.stringify(r.root.querySelectorAll('image').map(x=>x.attrs))),'Owner build: the picture comes from the engine’s pic/sg route; the credit is in About, not on the page');
    const t0 = r.sandbox.Date.now(), own = () => /^pic\/g\//.test(im().attrs.href || '');
    r.click('#nav-about'); check(deep(r.root.querySelector('.about')).includes('load from savegarage.dev'),'About, owner build: the pictures load from savegarage.dev'); r.click('[data-action="closeView"]');
    r.dispatch('error', im()); await flush();
    check(/^pic\/g\/shoessneakers_fr1_001\.webp/.test(im().attrs.href || ''),'No picture there (or no internet): our own picture of the style instead', im().attrs);
    r.advance(30000); await flush(); check(own(),'Half a minute later it is still our own');
    r.advance(31000); await flush(); check(im().attrs.href === `pic/sg/lucia/${a.item}.webp`,'After a minute his picture is asked again, without loading the page again', im().attrs);
    r.dispatch('error', im()); await flush(); r.advance(61000); await flush(); check(own(),'Failed twice: the next try waits two minutes'); r.advance(61000); await flush(); check(!own(),'and then comes');
    r.dispatch('error', im()); await flush(); r.dispatch('error', im()); await flush();
    check(!im() && r.root.querySelector('.wd-card').querySelector('.ph'),'Both pictures fail: the icon, never an empty box');
    // Outfits: the collage keeps the place of a piece whose picture fails and shows its icon
    r.click('[data-action="unlockTab"][data-tab="presets"]'); for (let k = 0; k < 4; k++) await flush();
    { const mos = () => r.root.querySelector('.of-card .of-mos'), cells = () => mos().querySelectorAll('.pic-box').length, n = cells(); check(n > 1 && mos().querySelectorAll('image').length === n,'Outfit collage: a picture a piece');
      for (let k = 0; k < n; k++) { const i = mos().querySelector('image'); r.dispatch('error', i); await flush(); }
      check(cells() === n && !mos().querySelector('image') && mos().querySelectorAll('.ph').length === n,'Every picture of the collage fails: an icon in every place, no white box', [n, cells()]); } }
  { h.scenario('test_mode'); h.click('[data-action="unlockTab"][data-tab="wardrobe"]'); for (let k = 0; k < 4; k++) await flush(); if (!q('.wd-cat[data-group="shoes"]')) h.click('[data-action="wardRetry"]'); await flush();
    const w = D.wardrobe(0, D.create('test_mode').state), want = w.filter(x=>x.group === 'shoes' && !x.owned && !x.story && !x.watch && !x.locked && !x.dropped).map(x=>x.i);
    h.click('[data-action="wardClear"]'); h.click('.wd-cat[data-group="shoes"]'); h.click('[data-action="wardGroupAdd"]');
    const got = w.filter(x=>!x.owned && q(`#wp-0-${x.i}`)?.checked).map(x=>x.i);
    check(want.length > 0 && w.some(x=>x.trial && want.includes(x.i)) && JSON.stringify(got) === JSON.stringify(want),'Trials open: Add all in this category adds the plain wanted list, trial pieces too', [got, want]); h.click('[data-action="resetAll"]'); }
  // a garment whose colours are not alike: normal, story, watch, trial, dropped, locked and an owned one in one card
  { const r = createHarness(false); await flush();
    const server = JSON.parse(JSON.stringify(D.create('clothing_names').state)), KIND = [{story:true},{watch:true},{},{trial:true},{dropped:true},{story:true,locked:'thrillbillies'},{owned:true}], COL = ['Red','Gold','Blue','Green','Grey','Pink','Black'];
    const mix = KIND.map((x, k)=>({i:k, cat:'Tops', label:`Tops ${k}`, owned:false, name:'Mixed top', group:'tops', style:1, colour:k + 1, cut:null, code:`mixed_fr1_001_00${k}`, item:`0000a0${k}0`, slot:'1c2d3e4f', trial:false, fam:'mix', famName:'Mixed Top', colourName:COL[k], rgb:'#123456', est:0, pic:null, ...x}));
    r.sandbox.fetch = async(url, options = {}) => { if (options.method === 'POST') { const body = JSON.parse(options.body || '{}');
        return {ok:true,json:async()=>url === '/api/wardrobe_list' ? {items:JSON.parse(JSON.stringify(mix))} : url === '/api/catalog' ? JSON.parse(JSON.stringify(D.catalog(body.kind,body.inv,'clothing_names',server.policy))) : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))}; };
    await r.timeouts.pop().fn(); await flush();
    r.click('#nav-about'); check(!/load from savegarage\.dev/.test(deep(r.root.querySelector('.about'))) && deep(r.root.querySelector('.about')).includes('Save Garage 1.56.0'),'About, a build without his pictures: no word that they load'); r.click('[data-action="closeView"]');
    r.click('[data-action="unlockTab"][data-tab="wardrobe"]'); for (let k = 0; k < 4; k++) await flush();
    const R = s => r.root.querySelector(s), box = k => R(`#wp-0-${k}`), dot = k => r.root.querySelectorAll('.wd-dot').find(d=>d.querySelector(`#wp-0-${k}`)), hit = () => R('.wd-pic').querySelector('.pic-hit').attrs.for, cur = () => deep(R('.wd-cur')).trim(), foot = () => R('.wd-foot') ? deep(R('.wd-foot')) : '', tick = (k, v) => { const b = box(k); b.checked = v; r.dispatch('change', b); };
    const SAY = [/Story/,/Hideout watch/,null,/Trial/,/Game removes it/,/Locked until the mission Thrillbillies is done, Story/,null];
    check(SAY.every((re, k)=>re ? dot(k).querySelector('.wd-mark') && re.test(box(k).attrs['aria-label']) && dot(k).attrs['data-name'].startsWith(COL[k] + ' · ') && re.test(dot(k).attrs['data-name'].replace(' · Story',', Story')) : !dot(k).querySelector('.wd-mark') && dot(k).attrs['data-name'] === COL[k] && !/\(/.test(box(k).attrs['aria-label'])),'Mixed garment: each special colour has its own mark, tooltip and spoken reason; the normal and the owned one have none', SAY.map((x, k)=>[dot(k).attrs['data-name'], box(k).attrs['aria-label']]));
    check(cur() === 'Blue' && hit() === 'wp-0-2' && !/Story|watch|Trial|removes|Locked/.test(foot()),'The card opens on the normal colour; the picture adds that one; its foot names no other colour’s status', [cur(), hit(), foot()]);
    tick(0, true); check(box(0).checked && cur() === 'Red' && foot().includes('Story'),'The story dot itself picks the story piece, and the card says Story', [cur(), foot()]);
    tick(0, false); check(!box(0).checked && cur() === 'Red' && !hit(),'Taken out again, still shown: the picture cannot add it', hit());
    tick(1, true); tick(1, false); check(cur() === 'Gold' && !hit() && foot().includes('Hideout watch'),'The same for a hideout watch');
    r.dispatch('click', dot(5)); check(cur() === 'Pink' && !hit() && foot().includes('Locked until the mission Thrillbillies is done') && !box(5).checked,'A locked colour: a tap shows it with its reason, nothing is picked');
    r.dispatch('click', dot(6)); check(cur() === 'Black' && !hit(),'An owned colour: only shown'); }
  // 2026-12-10 (owner's yes): a Mud Club stall piece on a save before Thrillbillies (the engine's locked: 'thrillbillies') is
  // shown unticked and disabled with the reason; no tick, row "Add", "All clothing" or forced event picks it; Prepare sends
  // no pick for it (the engine refuses one: save_stall_locked, in every language)
  { const w0 = D.wardrobe(0, D.create('clothing_names').state), lk = w0.filter(x=>x.locked === 'thrillbillies');
    check(lk.length === 2 && lk.every(x=>x.story && !x.owned) && lk[0].name === 'Sneakers','Demo data: two of Lucia’s story pieces are locked stall pieces (one of them Sneakers)');
    check(EN.wardStallLocked === 'Locked until the mission Thrillbillies is done' && EN.wardStallWhy === 'Owning it earlier stops that mission.'
      && EN.errors.save_stall_locked === 'A Mud Club shop piece is locked until the mission Thrillbillies is done. Owning it earlier stops that mission. Nothing was changed.','The stall lock texts in English, as written');
    for (const lang of Object.keys(h.sandbox.UI_LANGUAGES)) { const T = h.sandbox.UI_COPY[lang];
      check(['wardStallLocked','wardStallWhy'].every(k=>typeof T[k] === 'string' && T[k].includes('Thrillbillies') === (k === 'wardStallLocked') && (lang === 'en' || T[k] !== EN[k]))
        && typeof T.errors.save_stall_locked === 'string' && T.errors.save_stall_locked.includes('Thrillbillies') && (lang === 'en' || T.errors.save_stall_locked !== EN.errors.save_stall_locked),`${lang}: the stall lock texts and save_stall_locked are there and translated`); }
    h.scenario('clothing_names');
    const s = q('#ward-search'); s.value = 'sneakers'; h.dispatch('input',s); h.click('[data-action="wardRowOpen"]');
    const box = () => q(`#wp-0-${lk[0].i}`), line = () => qa('.piece-line').find(l=>l.querySelector(`#wp-0-${lk[0].i}`));
    check(box() && !box().checked && 'disabled' in box().attrs && deep(line()).includes(EN.wardStallLocked) && deep(line()).includes(EN.wardStallWhy) && cls(line().querySelector('.stall-lock')).includes('warn') && !q(`#pw-0-${lk[0].i}`),
      'A locked stall piece: unticked, disabled, "Locked until the mission Thrillbillies is done" and why, no "Wear it now"');
    check(qa('[data-ward]').some(b=>!('disabled' in b.attrs) && !b.checked),'The other pieces of the row stay open');
    h.click('[data-action="wardRowAdd"]');
    check(!box().checked && 'disabled' in box().attrs && qa('[data-ward]').some(b=>b.checked && !('disabled' in b.attrs)),'The row’s Add ticks the open pieces and leaves the locked one out');
    { const b = box(); delete b.attrs.disabled; b.checked = true; h.dispatch('change',b); }
    check(!box().checked && 'disabled' in box().attrs,'A forced tick of the locked piece is refused');
    h.click('[data-action="resetAll"]');
    const sel = '[data-action="toggleFeature"][data-feature="wardrobe"]';
    if (q(sel)) { if (q(sel).attrs['aria-pressed'] === 'true') h.click(sel); h.click(sel); for (let k = 0; k < 12; k++) await flush(); }
    if (!q('#ward-search')) h.click('[data-action="unlockTab"][data-tab="wardrobe"]');
    { const s2 = q('#ward-search'); s2.value = 'sneakers'; h.dispatch('input',s2); if (!box()) h.click('[data-action="wardRowOpen"]'); }
    check(!!q(sel) && box() && !box().checked && 'disabled' in box().attrs && deep(h.doc.getElementById('review-list')).includes('New clothes for Lucia'),'All clothing ticks clothes but never the locked stall piece');
    h.click('[data-action="resetAll"]'); { const s3 = q('#ward-search'); if (s3) { s3.value = ''; h.dispatch('input',s3); } } }
  { const sent = [], r = createHarness(false); await flush();
    const server = JSON.parse(JSON.stringify(D.create('clothing_names').state)), list = D.wardrobe(0, server), lk = list.find(x=>x.locked), open = list.find(x=>x.name === 'Sneakers' && !x.owned && !x.locked && !x.story && !x.watch);
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        if (url === '/api/wardrobe_list') return {ok:true,json:async()=>({items:JSON.parse(JSON.stringify(D.wardrobe(body.inv, server)))})};
        if (url === '/api/catalog') return {ok:true,json:async()=>JSON.parse(JSON.stringify(D.catalog(body.kind,body.inv,'clothing_names',server.policy)))};
        if (url === '/api/patch') return {ok:true,json:async()=>({job:server.job?.id || 1})};
        return {ok:true,json:async()=>({})}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    };
    await r.timeouts.pop().fn(); await flush();
    r.click('[data-action="unlockTab"][data-tab="wardrobe"]'); for (let k = 0; k < 4; k++) await flush();
    const Q = s => r.root.querySelector(s);
    { const s = Q('#ward-search'); if (s) { s.value = 'sneakers'; r.dispatch('input',s); } r.click('[data-action="wardRowOpen"]'); }
    { const b = Q(`#wp-0-${open.i}`); if (b) { b.checked = true; r.dispatch('change',b); } }
    { const b = Q(`#wp-0-${lk.i}`); if (b) { delete b.attrs.disabled; b.checked = true; r.dispatch('change',b); } }
    check(sent.some(p=>p.url === '/api/wardrobe_list') && Q(`#wp-0-${open.i}`)?.checked && Q(`#wp-0-${lk.i}`) && !Q(`#wp-0-${lk.i}`).checked,'Engine mode: an open Sneakers piece ticked, the locked one refused');
    r.click('[data-action="patch"]'); await flush();
    const ch = sent.find(p=>p.url === '/api/patch')?.body.changes.find(c=>c.src === 'wardrobe' && c.inv === 0);
    check(ch && JSON.stringify(ch.pick) === JSON.stringify([open.i]) && !ch.pick.includes(lk.i),'Prepare sends the wardrobe pick of the open piece only, no pick for the locked stall piece', JSON.stringify(ch)); }
  h.scenario('weapon_kit'); h.click('[data-action="resetAll"]');
  check(!q('#unlocks-picked') && !qa('[data-gw]').some(b=>b.checked && !b.disabled),'Undo all: the weapon kit picks go too');
  h.scenario('vehicles'); h.click('[data-action="resetAll"]');
  check(!q('#unlocks-picked') && !newRows().length && scCount() === '35/40' && addBtn() && label(addBtn()).includes('5 free'),'Undo all: the phone list picks go too (room 5 again)');
  // ---- Tattoos, About & credits, the Done page, a list that could not be read
  h.scenario('edit');
  check(pane('tattoos').querySelectorAll('.gun-name').map(label).slice(0,3).join('|') === 'Tattoo 1|Tattoo 2|Tattoo 3' && deep(pane('tattoos')).includes('Before 0.4.0 they were called outfits'),'Tattoos: "Tattoo n", and the note that they were called outfits');
  check(q('[data-action="catShow"]') && !q('#veh-grid'),'Before the list is read: "Show the vehicles", no grid (render() reads nothing)');
  h.scenario('about');
  { const t = deep(q('.main-card')); check(['via GTA Wiki','via XenoKing','(c) GTABase.com','github.com/NeonTideVI/neon-tide','OnlyMoisties/gta6-native-db','DurtyFree/gta-vi-data-dumps','Rockstar Games','GPL'].every(s=>t.includes(s)),'About & credits: the three picture labels, Neon Tide, OnlyMoisties, DurtyFree, Rockstar, the GPL'); }
  check(q('#nav-about') && !deep(q('.main-card')).split(SG_LINE).join('').includes('http'),'About: in Tools, plain text only (but the Save Garage line its terms require)');
  h.scenario('done_phone'); check(q('#phone-howto') && deep(q('#phone-howto')).includes('Scooter Bros'),'Done page after phone cars: "order one from Scooter Bros"');
  h.scenario('uploaded'); check(!q('#phone-howto'),'No hint after an upload without phone cars');
  h.scenario('catalog_error'); check(deep(pane('weapons')).includes(EN.errors.catalog_missing) && q('[data-action="catRetry"]') && q('[data-gun]'),'A list that could not be read: its reason and Try again; today\'s armory still works');
  check(h.fetches.length === 0,'0.4.0 demo scenes and clicks make zero requests');
  // the 25 new error codes: a text in every language and an error scene each
  for (const code of ['save_phone_full','save_items_limit','save_no_street_vehicle','not_released','trial_not_allowed','catalog_missing','no_credit_page','no_test_account','bad_kind']) {
    h.scenario('error:' + code); check(h.root.querySelector('.card-head p').textContent === EN.errors[code] && h.root.querySelector('[data-action="recover"]'),`error ${code}: its own text and a way back`); }
  // ---- real transport (memory only): read on a tab click; the credit click and Prepare send exactly the contract's shapes
  const real = createHarness(false); await flush();
  const posts = [];
  let server = D.create('edit').state;
  const vehicles = D.catalog('vehicles',0,'vehicles',server.policy);
  real.sandbox.fetch = async(url,options = {})=>{
    if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); posts.push({url,body});
      if (url === '/api/catalog') return {ok:true,json:async()=>JSON.parse(JSON.stringify(body.kind === 'vehicles' ? vehicles : D.catalog(body.kind,body.inv,'edit',server.policy)))};
      if (url === '/api/open_credit') return {ok:true,json:async()=>({ok:true})};
      if (url === '/api/patch') return {ok:true,json:async()=>({job:server.job.id})};
      return {ok:true,json:async()=>({})}; }
    return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
  };
  await real.timeouts.pop().fn();
  check(posts.length === 0 && real.root.querySelector('[data-action="catShow"]'),'Real mode: startup and the state poll read no list (render() never loads one)');
  real.click('[data-action="edCat"][data-cat="vehicles"]'); await flush();
  check(posts.filter(p=>p.url !== '/api/car_looks').length === 1 && posts.filter(p=>p.url === '/api/car_looks').length <= 1 && posts[0].url === '/api/catalog' && JSON.stringify(posts[0].body) === JSON.stringify({slot:'sdimg_SAVEDATASARC0001',kind:'vehicles',inv:0}),'A Vehicles tab click posts /api/catalog {slot, kind: vehicles, inv: 0} (+ at most one /api/car_looks, 2026-12-07)');
  const realImgs = real.root.querySelectorAll('image').filter(i=>(i.attrs.href || '').startsWith('pic/'));
  check(realImgs.length && realImgs.every(i=>/^pic\/v\/[a-z0-9_]+\.webp\?v=f02b157f$/.test(i.attrs.href)),'Pictures load from the engine: pic/v/<stem>.webp?v=<catalog version>');
  check(!real.root.querySelector('.pic-credit') && !posts.some(p=>p.url === '/api/open_credit'),'Real mode: no source label on the pictures, nothing opens by itself');
  for (const id of ['akane','avarus','alvinov1','buccaneer','pulsebike']) { if (!real.root.querySelector('.sc-pick')) real.click('[data-action="scOpen"]'); real.click(`[data-action="scAdd"][data-id="${id}"]`); }   // 0.8.5: Add car
  real.click('[data-action="scClose"]');
  real.click('[data-action="patch"]'); await flush();
  { const patch = posts.find(p=>p.url === '/api/patch'), ch = patch && patch.body.changes.find(c=>c.src === 'phone');
    check(ch && ch.inv === 0 && ch.idx === 0 && ch.value === 35 && ch.newValue === 40 && JSON.stringify(ch.pick) === JSON.stringify(['akane','avarus','alvinov1','buccaneer','pulsebike']) && Object.keys(ch).sort().join() === 'idx,inv,newValue,pick,src,value','Prepare sends {src: phone, inv: 0, idx: 0, value: 35, newValue: 40, pick: [5 ids]}');
    check(patch.body.changes.length === 1,'Only the phone change: the other new rows send nothing without picks'); }
  // Replace (2026-12-03): on a full phone list, a car from the save goes out and a picked car comes in, as one phone change
  { const full = D.catalog('vehicles',0,'vehicles_full',server.policy), sent = [];
    const r3 = createHarness(false); await flush();
    r3.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
        return {ok:true,json:async()=>url === '/api/catalog' ? JSON.parse(JSON.stringify(full)) : url === '/api/patch' ? {job:server.job.id} : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))}; };
    await r3.timeouts.pop().fn(); r3.click('[data-action="edCat"][data-cat="vehicles"]'); await flush();
    const out = full.mine.find(c=>c.where === 'garage' && c.swap && c.id !== 'avarus'), last = full.mine.find(c=>c.last), g = out.g, Q = sel => r3.root.querySelector(sel), doneOpen = () => { const b = Q('[data-action="rpDone"]'); return !!b && !('disabled' in b.attrs); };
    const rows3 = () => Q('#veh-scooter').querySelectorAll('.sc-car');   // 0.8.5: Your app cars (no By place tab)
    check(rows3().length === full.mine.length && rows3().every(li=>li.querySelector('.sc-pic')) && Q(`[data-action="rpOpen"][data-g="${g}"]`),'Your app cars: every car of the save as a row with its picture, this one with Swap');
    r3.click(`[data-action="rpOpen"][data-g="${g}"]`); await flush();
    check(Q('.rp-pair') && deep(Q('.rp-pair')).includes(out.name) && Q('[data-action="rpDone"]') && !doneOpen(),'Replace dialog: the car going out is shown; Replace waits for the new car');
    r3.dispatch('click', r3.root.querySelectorAll('.rp-pick').find(b=>b.attrs['data-id'] === 'avarus'));
    r3.click('[data-action="rpStep"][data-step="out"]');
    { const b = r3.root.querySelectorAll('.rp-pick').find(x=>x.attrs['data-g'] === last.g); check(b && 'disabled' in b.attrs && /only car out on the street/.test(b.attrs.title || ''),'On a full phone list the only street car cannot go out (the new car is put beside it), and the tile says why'); }
    r3.click('[data-action="rpStep"][data-step="in"]'); r3.dispatch('click', r3.root.querySelectorAll('.rp-pick').find(b=>b.attrs['data-id'] === 'avarus'));
    check(doneOpen() && deep(Q('.rp-pair')).includes('Avarus'),'Replace dialog: with both cars picked, Replace is open');
    r3.click('[data-action="rpDone"]');
    { const outRow = rows3().find(li=>(li.attrs.class || '').split(/\s+/).includes('out'));
      check(!Q('.rp-pair') && outRow && deep(outRow).includes(out.name) && deep(outRow).includes('Avarus'),'After Replace: the old car is marked, with the new car named'); }
    r3.click('[data-action="patch"]'); await flush();
    const ch = sent.find(p=>p.url === '/api/patch')?.body.changes.find(c=>c.src === 'phone');
    check(ch && ch.newValue === ch.value && JSON.stringify(ch.pick) === '["avarus"]' && JSON.stringify(ch.swap) === JSON.stringify([g]),'Prepare sends the phone change {pick: [avarus], swap: [the old car guid]}, the count unchanged'); }
  // 0.8.5 (the owner's PS5, 2026-12-09: "Hauners Brigade is not there even tho it shows in app in tool"): the game keeps
  // only the first 40 rows of the car list. A save with 42 rows: the 2 past the 40th say "Not in game", Add stops,
  // Remove (Trial) takes cars out (sent as the garagemove change's swap list), 2 removed bring both back. Names as in game.
  // 0.8.5e ("im switching cars also nothing is working!"): Swap works on the first 40 there (the engine puts the new car
  // in the old car's place), never on a car past the 40th.
  { const st = D.create('vehicles').state, cat = D.catalog('vehicles',0,'vehicles',st.policy), sent = [], base = cat.mine;
    cat.mine = Array.from({length:42}, (_, k)=>({...base[k % base.length], g:String(7700000000000 + k), row:k, cut:k >= 40, k:'', drive:[], driveN:{}, last:false, spot:false,
      street:k === 0, where:k === 0 ? 'personal' : 'exclusive', garage:null, swap:true, pending:k === 5, plateWhy:'not_parked', plateTrial:false,
      name:k === 40 ? 'Hauners Brigade' : k === 41 ? 'Pegassi Tempesta (police slicktop, config 22)' : k === 7 ? 'HVY Rhino Tank' : k === 5 ? 'Grotti Jugular' : `Test car ${k}`,
      game:k === 40 ? 'Brigade' : k === 41 ? 'Tempesta' : k === 7 ? 'Rhino Tank' : k === 1 ? 'Buccaneer' : null, app:k === 1 ? 'Flying Machine' : null, ver:k === 41 ? 'police slicktop, config 22' : null}));
    cat.garages = []; cat.phone = {...cat.phone, rows:42, cars:41, pending:1, room:0, why:'full'};
    const r7 = createHarness(false); await flush();
    r7.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
        return {ok:true,json:async()=>url === '/api/catalog' ? JSON.parse(JSON.stringify(body.kind === 'vehicles' ? cat : D.catalog(body.kind,body.inv,'vehicles',st.policy))) : url === '/api/patch' ? {job:'j-085d'} : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(st))}; };
    await r7.timeouts.pop().fn(); r7.click('[data-action="edCat"][data-cat="vehicles"]'); await flush(); await flush();
    const Q = s => r7.root.querySelector(s), QA = s => r7.root.querySelectorAll(s), has = (x,k)=>(x?.attrs.class || '').split(/\s+/).includes(k);
    const rowOfCar = k => QA('.sc-car').find(li=>li.querySelector(`[data-g="${7700000000000 + k}"]`) || deep(li.querySelector('.sc-text b')).trim() === cat.mine[k].name);
    const count = () => `${deep(Q('.sc-count b')).trim()}/${(deep(Q('.sc-count')).match(/\/\s*(\d+)/) || [])[1]}`, cutRows = () => QA('.sc-car').filter(li=>has(li,'cut'));
    check(Q('.sc-phone') && QA('.sc-car').length === 42 && count().includes('42/40'),'Over 40: all 42 cars listed, the count says 42/40');
    check(cutRows().length === 2 && deep(cutRows()[0]).includes('Not in game · #41') && deep(cutRows()[1]).includes('Not in game · #42') && cutRows().every(li=>li.querySelector('.sc-cut')),
      'Over 40: the 41st and 42nd cars say "Not in game · #41 / #42" (the game keeps the first 40 rows)');
    check(deep(cutRows()[0].querySelector('.sc-text b')).trim() === 'Brigade' && deep(cutRows()[1].querySelector('.sc-text b')).trim() === 'Tempesta' && deep(cutRows()[1]).includes('Police slicktop'),
      'Game names: "Brigade" (not "Hauners Brigade"), "Tempesta" with its version "Police slicktop" in the line under it');
    { const fm = QA('.sc-car').find(li=>deep(li.querySelector('.sc-text b')).trim() === 'Flying Machine'), rh = QA('.sc-car').find(li=>deep(li.querySelector('.sc-text b')).trim() === 'Rhino Tank');
      check(fm && deep(fm.querySelector('small')).includes('Buccaneer') && rh && !QA('.sc-text b').some(b=>deep(b).trim() === 'HVY Rhino Tank'),
        'Names: a car renamed in the app shows its app name ("Flying Machine") with its game name under it; the Rhino shows as "Rhino Tank"'); }
    { const ov = Q('.sc-over'), nb = QA('.sc-car').filter(li=>li.querySelector('.sc-nobuild'));
      check(ov && deep(ov).includes('the game keeps only the first 40') && deep(ov).includes('Brigade, Tempesta') && deep(ov).includes('Remove') && deep(ov).includes('Grotti Jugular (no build)'),
        'Over 40: a notice names the cars not in the game (Brigade, Tempesta), says to Remove 2 other cars, suggests the car with no build');
      check(nb.length === 1 && deep(nb[0]).includes('No build'),'The car with no build says "No build"'); }
    { const swaps = QA('[data-action="rpOpen"]');
      check(swaps.length === 39 && !rowOfCar(0).querySelector('[data-action="rpOpen"]') && cutRows().every(li=>!li.querySelector('[data-action="rpOpen"]')) && !Q('[data-action="scOpen"]'),
        'Over 40: Swap on the 39 cars the game keeps (not the only street car), none on the 2 past the 40th (a new car there would not show either), no Add car');
      check(/takes place #3/.test(rowOfCar(2).querySelector('[data-action="rpOpen"]')?.attrs.title || '') && deep(Q('.sc-over')).includes('works on cars #1 to #40') && QA('.sc-over b').some(x=>deep(x).trim() === 'Swap')
        && deep(Q('.sc-over')).includes('takes the old car’s place'),'Over 40: the notice says Swap works on cars #1 to #40, the Swap button says the new car takes place #3'); }
    // swap car #3 there: the count stays 42/40, the same 2 cars stay past the 40th, the new car keeps place #3
    r7.click(`[data-action="rpOpen"][data-g="${7700000000002}"]`); await flush(); await flush();
    { const pk = QA('.rp [data-action="rpIn"]')[0], inId = pk?.attrs['data-id'];
      r7.dispatch('click', pk); await flush();
      r7.click('[data-action="rpStep"][data-step="out"]'); await flush();
      { const t = QA('.rp-pick').find(b=>b.attrs['data-g'] === String(7700000000040));
        check(t && 'disabled' in t.attrs && /Past number 40/.test(t.attrs.title || ''),'Swap dialog over 40: a car past the 40th cannot go out, and its tile says why'); }
      r7.click('[data-action="rpStep"][data-step="in"]'); await flush();
      r7.dispatch('click', QA('.rp [data-action="rpIn"]').find(b=>b.attrs['data-id'] === inId)); await flush();
      r7.click('[data-action="rpDone"]'); await flush();
      const sw = rowOfCar(2);
      check(inId && count().includes('42/40') && cutRows().length === 2 && deep(cutRows()[0]).includes('#41') && deep(cutRows()[1]).includes('#42') && sw && has(sw,'out') && sw.querySelector('.sc-place') && deep(sw.querySelector('.sc-place')).includes('Keeps place #3'),
        'Swap over 40: still 42/40, the same 2 cars past the 40th, the swapped car says its new car keeps place #3');
      const before = sent.filter(x=>x.url === '/api/patch').length;
      r7.click('[data-action="patch"]'); await flush();
      const ch = sent.filter(x=>x.url === '/api/patch').length > before ? sent.filter(x=>x.url === '/api/patch').at(-1).body.changes.find(c=>c.src === 'phone') : null;
      check(ch && ch.newValue === ch.value && JSON.stringify(ch.pick) === JSON.stringify([inId]) && JSON.stringify(ch.swap) === JSON.stringify([String(7700000000002)]),
        'Prepare over 40 is open and sends the phone change {pick: [the new car], swap: [car #3]}, the count unchanged (the engine puts it in place #3)');
      r7.dispatch('click', Q(`[data-action="rpUndo"][data-g="${7700000000002}"]`)); await flush();
      check(!has(rowOfCar(2),'out') && QA('[data-action="rpOpen"]').length === 39,'Undo the swap: car #3 stays, 39 Swap buttons again'); }
    const gos = () => QA('[data-action="scGo"]');
    check(gos().length === 41 && !rowOfCar(0).querySelector('[data-action="scGo"]') && gos().every(b=>/out of your save/.test(b.attrs.title || '')),
      'Remove on every car but the only street car (a new car is put beside one)');
    check(gos().every(b=>has(b,'wide') && deep(b).includes('Remove')),'Over 40: each Remove button says "Remove" (the notice names it)');
    r7.dispatch('click', gos().find(b=>b.attrs['data-g'] === String(7700000000005))); await flush();
    r7.dispatch('click', gos().find(b=>b.attrs['data-g'] === String(7700000000009))); await flush();
    { const gone = QA('.sc-car').filter(li=>has(li,'gone'));
      check(gone.length === 2 && gone.every(li=>deep(li).includes('Leaves your save') && deep(li).includes('Trial') && li.querySelector('[data-action="scKeep"]') && !li.querySelector('[data-action="studioOpen"]')),
        'Remove: 2 cars marked "Leaves your save" with the Trial label and Undo'); }
    check(count().includes('40/40') && !cutRows().length && !Q('.sc-over') && !!Q('[data-action="rpOpen"]'),'2 removed: 40/40, Brigade and Tempesta are in the game again, Swap is back');
    check(gos().length > 0 && !gos().some(b=>has(b,'wide')),'Not over 40: Remove is the small x button (its word for screen readers)');
    check(/Cars taken out of your save/.test(deep(r7.doc.getElementById('review-list'))) && /2 removed/.test(deep(r7.doc.getElementById('review-list'))) && /Grotti Jugular: removed from your save/.test(deep(r7.doc.getElementById('review-list'))),
      'Review: "Cars taken out of your save · 2 removed" with each car');
    r7.click('[data-action="patch"]'); await flush();
    { const ch = sent.filter(x=>x.url === '/api/patch').at(-1)?.body.changes.find(c=>c.src === 'garagemove');
      check(ch && ch.value === 0 && ch.newValue === 1 && JSON.stringify(ch.swap) === JSON.stringify([String(7700000000005), String(7700000000009)]) && !('moves' in ch),
        'Prepare sends {src: garagemove, value 0, newValue 1, swap: [the 2 cars]} and no moves'); }
    r7.dispatch('click', Q(`[data-action="scKeep"][data-g="${7700000000009}"]`)); await flush();
    check(count().includes('41/40') && cutRows().length === 1 && deep(cutRows()[0]).includes('Tempesta') && deep(cutRows()[0]).includes('#41') && deep(Q('.sc-over')).includes('Tempesta'),
      'Undo one: 41/40, Tempesta (now 41st) is not in the game again');
    for (const k of [9, 10]) r7.dispatch('click', gos().find(b=>b.attrs['data-g'] === String(7700000000000 + k)));
    await flush();
    check(count().includes('39/40') && !cutRows().length && !!Q('[data-action="scOpen"]'),'3 removed: 39/40, Add car is back');
    // a new car's plate can be typed now (owner: "i cant modify plates! i cant type inside"), a Trial
    r7.click('[data-action="scOpen"]'); await flush(); r7.click('[data-action="scAdd"][data-id="akane"]'); await flush(); r7.click('[data-action="scClose"]'); await flush();
    r7.dispatch('click', QA('.sc-car').filter(li=>has(li,'new'))[0]?.querySelector('[data-action="studioOpen"]')); await flush();
    r7.click('[data-action="studioTab"][data-tab="plate"]'); await flush();
    { const box = Q('#studio-plate');
      check(box && Q('.st-plate-trial') && deep(Q('.st-plate-trial')).includes('Trial') && !Q('.st-plate-how'),'Car Studio, new car: the plate box is there to type in, with a Trial note');
      const shown = () => r7.doc.getElementById('st-plate-show')?.innerHTML || '';
      box.value = 'abc 123'; r7.dispatch('input', box);
      // two pieces go either side of the emblem, as most plates in the game's saves (review 3: 312 of the 417 different plates
      // in the owner's saves and testdata have the shape 'xxx  xxx', 2 the shape 'xxx xxx '; engine test_car_studio P)
      check(box.value === 'ABC 123' && shown().replace(/<[^>]*>/g,'') === 'ABC123' && /pl-emb/.test(shown()),'Typing a plate: capitals, shown on the plate either side of the emblem');
      box.value = 'abc  123'; r7.dispatch('input', box);
      check(box.value === 'ABC  123' && shown().replace(/<[^>]*>/g,'') === 'ABC123' && /pl-emb/.test(shown()),'8 places with the 2 blanks in the middle: either side of the emblem');
      // review 2 (0.8.9): one piece goes from place 1, spaces after, as the game's saves hold those ('xxxxx   ', 'xxxxxx  ')
      box.value = 'abcde'; r7.dispatch('input', box);
      check(box.value === 'ABCDE' && shown().replace(/<[^>]*>/g,'').trim() === 'ABCDE' && !/pl-emb/.test(shown()),'One piece: from place 1, no emblem gap');
      box.value = 'abc 123'; r7.dispatch('input', box); }      // the plate the checks below send
    r7.click('[data-action="studioDone"]'); await flush();
    r7.click('[data-action="patch"]'); await flush();
    { const b = sent.filter(x=>x.url === '/api/patch').at(-1)?.body, ph = b?.changes.find(c=>c.src === 'phone'), gm = b?.changes.find(c=>c.src === 'garagemove');
      check(ph && JSON.stringify(ph.pick) === JSON.stringify(['akane|p=ABC 123']) && gm && gm.swap.length === 3,'Prepare: the new car goes with its plate (akane|p=ABC 123), the 3 cars out with it'); }
    // owned cars: a plate the Trial lets through can be typed; any other reason still says why not
    { const own = {k:'0000beef',plate:'BOB  RU',plateWhy:'street_record',plateTrial:true,rim:null,paint:null,mods:{}}, locked = {...own, k:'0000dead', plateWhy:'layout', plateTrial:false};
      cat.items.find(x=>x.id === 'emerus').own = [own, locked];
      cat.mine[2] = {...cat.mine[2], id:'emerus', k:'0000beef', plateWhy:'street_record', plateTrial:true}; cat.mine[3] = {...cat.mine[3], id:'emerus', k:'0000dead', plateWhy:'layout', plateTrial:false};
      const r8 = createHarness(false); await flush();
      r8.sandbox.fetch = r7.sandbox.fetch; await r8.timeouts.pop().fn(); r8.click('[data-action="edCat"][data-cat="vehicles"]'); await flush(); await flush();
      r8.click('[data-action="studioOpen"][data-own="0000beef"]'); await flush(); r8.click('[data-action="studioTab"][data-tab="plate"]'); await flush();
      check(r8.root.querySelector('#studio-plate') && deep(r8.root.querySelector('.st-plate-trial')).includes('street car'),'Car Studio, owned street car: the plate box, a Trial note saying the game may put its own plate back');
      r8.click('[data-action="studioClose"]'); await flush();
      r8.click('[data-action="studioOpen"][data-own="0000dead"]'); await flush(); r8.click('[data-action="studioTab"][data-tab="plate"]'); await flush();
      check(!r8.root.querySelector('#studio-plate') && deep(r8.root.querySelector('.st-plate-how')).includes('can’t be changed'),'Car Studio, a plate no Trial covers: no box, and it says why'); }
  }
  // 0.6.5 the game's outfit list (Trial): Lucia 3 of 10 in use, Jason full (11 with the hidden 6th); add, Remove, replace
  { const sent = [], st6 = D.create('test_mode').state;
    const r6 = createHarness(false); await flush();
    r6.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
        return {ok:true,json:async()=>url === '/api/catalog' ? JSON.parse(JSON.stringify(D.catalog(body.kind,body.inv,'test_mode',st6.policy))) : url === '/api/patch' ? {job:server.job.id} : url === '/api/outfit_editor' ? D.outfitEditor() : url === '/api/pocket' ? D.pocket() : url === '/api/outfit_editor_check' ? {problems:{lucia:{'563e915a':[]}}} : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(st6))}; };
    await r6.timeouts.pop().fn();
    const Q = s => r6.root.querySelector(s), QA = s => r6.root.querySelectorAll(s), rl = () => deep(r6.doc.getElementById('review-list'));
    r6.click('[data-action="unlockTab"][data-tab="presets"]'); await flush();
    check(Q('[data-action="presetTab"][data-tab="list"]') && deep(Q('[data-action="presetTab"][data-tab="list"]')).includes('Game outfit list'),'Outfits: a "Game outfit list" chip');
    // 0.6.5 ("all the outfits are broken"): the game's list is the first tab and opens first; the looks tab is "Wear now"
    { const chips = QA('.mod-chips [data-action="presetTab"]');
      check(Q('.of-views') && cls(Q('.of-view[data-view="ready"]')).includes('on') && Q('.nlist-pick') && chips.length === 4 && chips[0].attrs['data-tab'] === 'list' && cls(chips[0]).includes('on') && deep(chips[1]).includes('Wear now') && chips[3].attrs['data-tab'] === 'editor' && deep(chips[3]).includes('Outfit editor'),
        'Outfits open on the Game outfit list, its chip first; the looks tab is called Wear now; Outfit editor last'); }
    { // 0.7.6 Outfit editor (Trial): Save Garage's, by NotHGM. Pick a place, add a piece, Check, then Prepare sends 'outfitEditor'
      r6.click('[data-action="presetTab"][data-tab="editor"]'); await flush(); await flush();
      check(sent.some(x=>x.url === '/api/outfit_editor') && QA('.oe-slot').length === 11 && deep(Q('.oe-intro')).includes('Save Garage by NotHGM') && Q('.oe-intro .trial'),
        'Outfit editor: loads /api/outfit_editor, the 11 outfit places, a Trial note crediting Save Garage by NotHGM');
      check(!Q('.oe-edit') && deep(QA('.oe-slot')[0]).includes('3 pieces') && deep(QA('.oe-slot')[1]).includes('Free place'), 'Outfit editor: a filled place says its pieces, an empty one says Free place');
      r6.click('[data-action="oeSlot"][data-slot="563e915a"]'); await flush();
      check(Q('.oe-edit') && Q('#oe-label') && QA('.oe-add').length === 7 && !QA('.oe-piece').length, 'Outfit editor: the place opens; Lucia’s 7 pieces to add, none in it yet');
      r6.click('[data-action="oeAdd"][data-id="2beab321"]'); await flush();
      r6.click('[data-action="oeAdd"][data-id="22bb33cc"]'); await flush();
      check(QA('.oe-piece').length === 1 && deep(Q('.oe-piece')).includes('High-Top Sneakers') && Q('.oe-slot[data-slot="563e915a"]').attrs.class.includes('changed'),
        'Outfit editor: a second pair of shoes swaps the first (one piece per place on the body); the place is marked Changed');
      r6.click('[data-action="oeAdd"][data-id="a5ac3cfb"]'); await flush();
      check(QA('.oe-piece').length === 2 && Q('[data-action="presetTab"][data-tab="editor"]') && deep(Q('[data-action="presetTab"][data-tab="editor"]')).includes('1'), 'Outfit editor: jeans added; the chip counts 1 changed outfit');
      // 2026-12-11: the changed outfit place has its line in the Review and counts in the Trial note (it was counted and sent before, but not listed)
      const trialN = () => +(/Trial picks: (\d+)\./.exec(deep(r6.doc.getElementById('review-list').querySelector('.basket-trial'))) || [0, 0])[1], oeN = trialN();
      check(rl().includes('Outfit editor for Lucia') && rl().includes('1 outfit place') && oeN >= 1, 'Outfit editor: the Review has a line for the changed outfit place, and the Trial note counts it', oeN);
      r6.click('[data-action="oeCheck"]'); await flush(); await flush();
      const ck = sent.filter(x=>x.url === '/api/outfit_editor_check').at(-1);
      check(ck && JSON.stringify(ck.body.edit) === JSON.stringify({lucia:{slots:{'563e915a':{kits:[['22bb33cc','44e21c90'],['a5ac3cfb','44e21c90']],label:'cbe62f7c'}}}}) && Q('.oe-check')?.attrs.class === 'oe-check ok',
        'Outfit editor: Check posts the edit (nothing written) and says every piece can be written');
      r6.click('[data-action="patch"]'); await flush(); await flush();
      const pb = sent.filter(x=>x.url === '/api/patch').at(-1);
      check(pb && JSON.stringify(pb.body.outfitEditor) === JSON.stringify(ck.body.edit), 'Outfit editor: Prepare changes sends it as outfitEditor, in the same /api/patch'); sent.splice(sent.indexOf(pb), 1);   // the tests below read the first /api/patch
      r6.click('[data-action="oeReset"]'); await flush();
      check(!QA('.oe-slot').some(x=>x.attrs.class.includes('changed')) && !QA('.oe-piece').length, 'Outfit editor: Undo changes puts the place back');
      check(!rl().includes('Outfit editor for') && trialN() === oeN - 1, 'Outfit editor: Undo takes its Review line out and one off the Trial note');
      r6.click('[data-action="presetTab"][data-tab="list"]'); await flush(); }
    { // 2026-12-08 Pocket items (Trial): Save Garage's consumables, by NotHGM, in the Weapons tab. Tick = fill to the most
      r6.click('[data-action="edCat"][data-cat="weapons"]'); await flush(); await flush(); await flush();
      const rows = QA('.pk-row');
      check(sent.some(x=>x.url === '/api/pocket') && Q('#pocket') && deep(Q('#pocket')).includes('Save Garage by NotHGM') && deep(Q('#pocket')).includes('Trial') && rows.length === 4,
        'Pocket items: /api/pocket loads, 4 items for Lucia, Trial, credited to Save Garage by NotHGM');
      check(deep(rows[0]).includes('Adrenaline') && deep(rows[0]).includes('3') && deep(rows[2]).includes('full') && Q('[data-pocket="10000002"]').attrs.disabled !== undefined,
        'Pocket items: Adrenaline 1 → 3; Cigarettes already full, not tickable');
      { const b = Q('[data-pocket="10000000"]'); b.checked = true; r6.dispatch('change', b); await flush(); }
      check(deep(r6.doc.getElementById('review-list')).includes('Pocket items for Lucia') && deep(r6.doc.getElementById('review-list')).includes('Adrenaline 1 → 3'),
        'Pocket items: a tick shows in Review (Adrenaline 1 → 3)');
      r6.click('[data-action="pocketAll"]'); await flush();
      check(QA('[data-pocket]').filter(x=>x.checked).length === 3, 'Fill all ticks the 3 that are not full');
      r6.click('[data-action="patch"]'); await flush(); await flush();
      const pb = sent.filter(x=>x.url === '/api/patch').at(-1);
      check(pb && JSON.stringify(pb.body.pocket) === JSON.stringify({lucia:['10000000','10000001','10000003']}), 'Prepare changes sends them as pocket, in the same /api/patch'); sent.splice(sent.indexOf(pb), 1);
      r6.click('[data-action="pocketAll"]'); await flush();
      check(!QA('[data-pocket]').some(x=>x.checked), 'Untick all clears them');
      r6.click('[data-action="unlockTab"][data-tab="presets"]'); await flush(); }
    { // 2026-12-08 My Scooter App Cars: the app's list with N/40, Swap per car, + Add car (a picker by class, with search)
      r6.click('[data-action="edCat"][data-cat="vehicles"]'); await flush(); await flush(); await flush();
      const tab = Q('.sc-phone');   // 0.8.5: your app cars are the Vehicles view itself
      if (!tab) console.log('SKIP My Scooter App Cars: no Your cars in this scene');
      else {
        check(Q('.sc-phone') && deep(Q('.sc-phone')).includes('My Scooter Bros App Cars') && /^\d+$/.test(deep(Q('.sc-count b')).trim()) && deep(Q('.sc-count')).includes('/40') && QA('.sc-car').length > 0,
          'My Scooter Bros App Cars: the phone shows the cars and N/40');
        const n0 = Number(deep(Q('.sc-count b')).trim());
        const hasCls = (x,k)=>(x.attrs.class || '').split(/\s+/).includes(k), newCars = ()=>QA('.sc-car').filter(x=>hasCls(x,'new')), oldCars = ()=>QA('.sc-car').filter(x=>!hasCls(x,'new'));
        r6.click('[data-action="scOpen"]'); await flush(); await flush();
        const opts = QA('[data-action="scAdd"]');
        check(Q('.sc-pick') && opts.length > 0 && QA('.sc-pick [data-action="scCls"]').length >= 2, 'Add car: a picker with class chips and cars');
        r6.click('[data-action="scAdd"]'); await flush();
        check(Number(deep(Q('.sc-count b')).trim()) === n0 + 1 && newCars().length >= 1, 'Add car: the count goes up by one and the car shows under Coming in');
        r6.click('[data-action="scClose"]'); await flush();
        r6.dispatch('click', newCars()[0]?.querySelector('[data-action="scRemove"]')); await flush();
        check(Number(deep(Q('.sc-count b')).trim()) === n0, 'Remove: the count goes back');
        { // 0.8.3 (car audit): the one car Jason or Lucia drives (the game's vehicle tracking) can't be swapped: the engine
          // refuses vehicle_active, so the page shows "You drive it" in place of Swap
          const drv = oldCars().filter(x=>deep(x).includes('You drive it'));
          check(drv.length === 1 && !drv[0].querySelector('[data-action="rpOpen"]') && !!drv[0].querySelector('.sc-keep'),
            'Swap: the only car Jason or Lucia drives shows "You drive it", no Swap button'); }
        const sw = oldCars().map(x=>x.querySelector('[data-action="rpOpen"]')).find(Boolean);
        check(!!sw, 'Swap: every car in the app has a Swap button');
        if (sw) { r6.dispatch('click', sw); await flush(); check(!!Q('.rp') && QA('.rp .rp-side').some(x=>hasCls(x,'set')), 'Swap: opens the Replace dialog with this car going out');
          // 2026-12-08 owner: "when we swap ... see the car pictures": pick the car coming in, Done; the row shows both pictures
          const n1 = Number(deep(Q('.sc-count b')).trim());
          r6.dispatch('click', QA('.rp [data-action="rpIn"]')[0]); await flush();
          r6.click('[data-action="rpDone"]'); await flush(); await flush();
          const row = QA('.sc-car').find(x=>hasCls(x,'out'));
          check(!!row && row.querySelectorAll('.sc-pair .sc-pic').length === 2 && !!row.querySelector('.sc-was') && !!row.querySelector('.sc-new')
                && /Swaps to\s+\S/.test(deep(row)) && !!row.querySelector('[data-action="rpUndo"]'),
                'Swap done: the row shows the car going out and the car coming in, both with a picture, and Undo');
          check(Number(deep(Q('.sc-count b')).trim()) === n1, 'Swap done: the app count stays the same (one out, one in)');
          r6.dispatch('click', row.querySelector('[data-action="rpUndo"]')); await flush();
          check(!QA('.sc-car').some(x=>hasCls(x,'out')) && Number(deep(Q('.sc-count b')).trim()) === n1, 'Undo: the swap is gone');
        }
      }
      r6.click('[data-action="unlockTab"][data-tab="presets"]'); await flush(); }
    r6.click('[data-action="presetTab"][data-tab="normal"]');
    check(deep(Q('#pane-presets')).includes('save slot the game’s wardrobe does not list'.replace('’', "'")) && deep(Q('#pane-presets')).includes('add it from the Game outfit list') && Q('#outfit-bar'),
      'Wear now: says these go into a slot the wardrobe does not list, and where to add an outfit for the wardrobe');
    r6.click('[data-action="presetTab"][data-tab="list"]');
    r6.click('[data-action="ofView"][data-view="slots"]');
    const slots = QA('.nlist-slot');
    check(slots.length === 11 && cls(slots[5]).includes('hidden') && deep(slots[5]).includes('never shows') && deep(slots[3]).includes('Free place (was Soldier)') && cls(slots[0]).includes('used'),
      'The list: 11 slots in the save’s order, the 6th never shown in game, a leftover shown as empty');
    // 2026-12-10: three big tabs with counts; every outfit is in exactly one of the first two
    { const views = QA('.of-view'), N0 = D.catalog('outfits',0,'test_mode',st6.policy).named.items; check(views.length === 3 && cls(views[2]).includes('on') && deep(views[0]).includes(String(N0.filter(x=>!x.story).length)) && deep(views[1]).includes(String(N0.filter(x=>x.story).length)) && deep(views[2]).includes('3/10') && deep(Q('.of-meter')).includes('Outfit slots used'),'Three tabs with counts and the "Outfit slots used" bar');
      r6.click('[data-action="ofView"][data-view="ready"]'); const a = QA('[data-npick]').map(x=>+x.attrs['data-npick']); r6.click('[data-action="ofView"][data-view="story"]'); const b = QA('[data-npick]').map(x=>+x.attrs['data-npick']);
      check(JSON.stringify([...a, ...b].sort((x, y)=>x - y)) === JSON.stringify(N0.map(x=>x.n).sort((x, y)=>x - y)) && a.length && b.length,'Ready-made and Story outfits together hold every outfit once'); }
    check(deep(Q('#pane-presets')).includes('Overnight Charges · bunny pyjamas') && QA('.nlist-pick').every(x=>x.querySelector('.trial')) && deep(Q('.ofx-ps5')).includes('Tested on a PS5 by Save Garage') && !/Tested on (your|a) PS5(?! by Save Garage)/.test(deep(Q('#pane-presets')).replace(/not tested on your PS5 yet/g,'')),'Story outfits: the game name with its variant, every one a Trial; the PS5 test is named as Save Garage’s, not as ours');
    { const card = QA('.nlist-pick').find(x=>x.querySelector('#nl-0-7')), all = card.querySelector('[data-action="ofAll"]'); check(card.querySelectorAll('.of-garments li').length === 3 && deep(all).includes('Show all 7') && deep(card).includes('Costume') === false,'A card lists 3 pieces and "Show all 7"');
      r6.dispatch('click',all); const c2 = QA('.nlist-pick').find(x=>x.querySelector('#nl-0-7')); check(c2.querySelectorAll('.of-garments li').length === 7 && deep(c2).includes('Costume pieces: 1'),'Show all: every piece, the nameless costume piece counted'); r6.dispatch('click',c2.querySelector('[data-action="ofAll"]')); }
    { const s = Q('#of-q'); s.value = 'mall'; r6.dispatch('input',s); check(QA('.nlist-pick').length === 1 && Q('#nl-0-5'),'Search "mall": Mall Rats only'); check(Q('#of-q') === s && Q('#of-list') && Q('#of-chips'),'The search box stays the same element: typing goes on (Asian keyboards too)'); const s2 = Q('#of-q'); s2.value = ''; r6.dispatch('input',s2); }
    r6.click('[data-action="ofView"][data-view="ready"]');
    { r6.click('[data-action="ofF"][data-f="have"]'); check(QA('.nlist-pick').length === 1 && Q('#nl-0-0') && deep(Q('.nlist-pick')).includes('Already in this save.') && Q('.nlist-pick [data-nclear="563e915a"]'),'Filter "In this save": the one the save holds, with its own Remove');
      r6.click('[data-action="ofF"][data-f="free"]'); check(QA('.nlist-pick').length && QA('.nlist-pick').every(x=>!x.querySelector('[data-npick]').checked),'Filter "Free to add": only outfits the save lacks'); r6.click('[data-action="ofF"][data-f="all"]'); }
    check(!Q('.sg-credit') && !deep(Q('.ofx')).includes('Based on Save Garage'),'The outfit list has no credit line: it is in About and on GitHub (the owner, 2026-12-10)');
    check(Q('#nl-0-0') && Q('#nl-0-0').checked && 'disabled' in Q('#nl-0-0').attrs && Q('.ofx-ps5 .nlist-pick') && deep(Q('.ofx-ps5')).includes('Tested on a PS5') && QA('.nlist-pick').filter(x=>!x.querySelector('[data-npick]')?.checked).every(x=>x.querySelector('.trial')) && Q('.ofx-have #nl-0-0'),
      'An outfit already in the list is ticked and fixed (under Already in the wardrobe); Tested on a PS5 group; the game name with its variant; every one to add a Trial');
    { const t = Q('#nl-0-1005'), tile = QA('.nlist-pick').find(x=>x.querySelector('#nl-0-1005'));
      check(t && !t.checked && tile && deep(tile).includes('Workout') && QA('.ofx-ours .nlist-pick').includes(tile) && deep(Q('.ofx-ours')).includes('Our looks') && deep(Q('.ofx-ours')).includes('“Outfit”'),
        '0.6.5: one of our looks is in the game list too, in the Our looks group (saved under the game name “Outfit”), not PS5-tested'); }
    r6.click('[data-action="ofView"][data-view="slots"]');
    check(!Q('[data-nclear="880274e1"]') && Q('[data-nclear="6d89bedc"]') && deep(slots[2]).includes('Worn now'),'The slot worn now has no Remove box; another outfit in use has one');
    r6.click('[data-action="ofView"][data-view="story"]');
    { const b = Q('#nl-0-10'); b.checked = true; r6.dispatch('change',b); check(rl().includes('Dealer'),'A pick is in the Review'); r6.click('[data-action="ofClear"]'); check(!Q('#nl-0-10').checked && !rl().includes('Dealer'),'Clear picks takes it out again');
      r6.click('[data-action="ofView"][data-view="slots"]'); { const c = Q('[data-nclear="563e915a"]'); c.checked = true; r6.dispatch('change',c); } r6.click('[data-action="ofView"][data-view="story"]');
      check(/remov/i.test(deep(Q('#nlist-bar'))) && !('disabled' in Q('[data-action="ofClear"]').attrs),'Only a Remove ticked: Clear picks is open'); r6.click('[data-action="ofClear"]');
      check(!/remov/i.test(deep(Q('#nlist-bar'))) && 'disabled' in Q('[data-action="ofClear"]').attrs,'Clear picks takes a ticked Remove back too');
      r6.click('[data-action="ofF"][data-f="trial"]'); r6.click('[data-action="presetWho"][data-who="1"]'); for (let k = 0; k < 3; k++) await flush(); { const f = Q('[data-action="ofF"][data-f="all"]'); check(!f || f.attrs['aria-pressed'] === 'true','The other character starts with the filter All'); }
      r6.click('[data-action="presetWho"][data-who="0"]'); for (let k = 0; k < 3; k++) await flush(); check(Q('[data-action="ofF"][data-f="all"]').attrs['aria-pressed'] === 'true','and back: All as well'); r6.click('[data-action="ofView"][data-view="story"]'); }
    { const b = Q('#nl-0-5'); b.checked = true; r6.dispatch('change',b); }
    check(deep(Q('[data-action="ofReview"]')).includes('Add selected to free slots') && deep(Q('[data-action="ofReview"]')).includes('1') && !('disabled' in Q('[data-action="ofReview"]').attrs),'Add selected to free slots: open once something is picked');
    check(Q('#nl-0-5').checked && deep(Q('#nlist-bar')).includes('7') && rl().includes('Lucia’s outfit list in the game') && rl().includes('Mall Rats'),'A pick: the bar counts it against the 7 free, Review lists it');
    r6.click('[data-action="presetWho"][data-who="1"]'); await flush();
    r6.click('[data-action="presetTab"][data-tab="list"]');
    { const b = Q('#nl-1-13'); check(b && 'disabled' in b.attrs,'Jason’s list is full: no new outfit until a slot is removed');
      b.checked = true; r6.dispatch('change',b); check(!Q('#nl-1-13').checked,'A forced pick on a full list is refused'); }
    r6.click('[data-action="ofView"][data-view="slots"]');
    { const c = Q('[data-nclear="563e915a"]'); c.checked = true; r6.dispatch('change',c); }
    { const on = Q('[data-nclear="563e915a"]').checked; r6.click('[data-action="ofView"][data-view="story"]'); check(on,'Remove on slot 1 is ticked'); }
    check(!('disabled' in Q('#nl-1-13').attrs) && rl().includes('Jason’s outfit list: removed'),'Remove on slot 1: Review says so, and one outfit may go in');
    { const b = Q('#nl-1-13'); b.checked = true; r6.dispatch('change',b); }
    { const b = Q('#nl-1-14'); b.checked = true; r6.dispatch('change',b); check(!Q('#nl-1-14').checked,'Only as many new ones as slots removed (the list stays at 10 shown)'); }
    // 2026-12-06: an accepted tick of an outfit with a photo puts it on Jason; the picks go back as they were after
    { const b = Q('#nl-1-13'); b.checked = false; r6.dispatch('change',b); }
    r6.click('[data-action="ofView"][data-view="ready"]');
    { const b = Q('#nl-1-6'); b.checked = true; r6.dispatch('change',b);
      check(Q('#nl-1-6').checked && deep(Q('.who-stage-name')).trim() === 'SWAT' && /jason_list_swat\.webp/.test(Q('.who-stage-pic image')?.attrs.href || ''),'Ticking SWAT (room made by Remove) puts SWAT on Jason in the big picture');
      const u = Q('#nl-1-6'); u.checked = false; r6.dispatch('change',u); }
    check(!Q('#nl-1-6').checked,'(SWAT out again)'); r6.click('[data-action="ofView"][data-view="story"]');
    { const b = Q('#nl-1-13'); b.checked = true; r6.dispatch('change',b); check(Q('#nl-1-13').checked,'(picks back: The Cartel Heist)'); }
    r6.click('[data-action="patch"]'); await flush();
    const chs = sent.find(p=>p.url === '/api/patch')?.body.changes || [], l = chs.find(c=>c.src === 'named' && c.inv === 0), j = chs.find(c=>c.src === 'named' && c.inv === 1);
    check(l && l.value === 3 && l.newValue === 4 && JSON.stringify(l.pick) === '[5]' && !l.clear && !l.place && Object.keys(l).sort().join() === 'idx,inv,newValue,pick,src,value','Prepare sends Lucia’s {src: named, pick: [5]}, 3 -> 4');
    check(j && j.value === 11 && j.newValue === 11 && JSON.stringify(j.pick) === '[13]' && JSON.stringify(j.clear) === '["563e915a"]' && JSON.stringify(j.place) === '[[13,"563e915a"]]','and Jason’s replace: {pick: [13], clear: [slot 1], place: [[13, slot 1]]}, the count unchanged'); }
  // 2026-12-03: cars put in the hidden pool list: a Move note on the phone list, and Prepare sends the phonefix row
  { const sent = [], st5 = JSON.parse(JSON.stringify(server)), full = D.catalog('vehicles',0,'vehicles',server.policy);
    st5.slots[0].items.push({src:'phonefix',inv:0,idx:0,kind:'phonefix',name:'Added cars: moved into Scooter Bros',value:0,max:1,cars:18});
    const r5 = createHarness(false); await flush();
    r5.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
        return {ok:true,json:async()=>url === '/api/catalog' ? JSON.parse(JSON.stringify(full)) : url === '/api/patch' ? {job:server.job.id} : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(st5))}; };
    await r5.timeouts.pop().fn(); r5.click('[data-action="edCat"][data-cat="vehicles"]'); await flush();
    const note = r5.root.querySelector('[data-action="phoneRepair"]');
    check(note && deep(r5.root.querySelector('#veh-scooter')).includes('18 cars you added are not in the Scooter Bros app'),'Pool cars: Vehicles says 18 added cars are not in Scooter Bros, with a Move button (0.8.5: above your app cars)');
    r5.click('[data-action="phoneRepair"]'); r5.click('[data-action="patch"]'); await flush();
    const ch = sent.find(p=>p.url === '/api/patch')?.body.changes.find(c=>c.src === 'phonefix');
    check(ch && ch.value === 0 && ch.newValue === 1,'Pool cars: Prepare sends {src: phonefix, value: 0, newValue: 1}'); }
  // Save Swap (2026-12-03): picking a save shows its cars with pictures, read through /api/swap_cars {id}
  { const sent = [], r4 = createHarness(false, new Map([['axo.swapMine', JSON.stringify(['Player','Friend_99'])]])); await flush();   // 0.7.6: Friend_99 marked as my account
    const src = D.swapSources().items[0], cars = D.swapCars(src.id);
    r4.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
        return {ok:true,json:async()=>url === '/api/swap_sources' ? JSON.parse(JSON.stringify(D.swapSources())) : url === '/api/swap_cars' ? JSON.parse(JSON.stringify(cars)) : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))}; };
    await r4.timeouts.pop().fn(); r4.click('[data-action="swapLoad"]'); await flush();
    const radio = r4.root.querySelectorAll('input').find(i=>i.attrs['data-swap'] === src.id); radio.checked = true; r4.dispatch('change', radio); await flush(); await flush();
    const box = r4.root.querySelector('.swap-sum'), call = sent.filter(p=>p.url === '/api/swap_cars');
    check(call.length === 1 && JSON.stringify(call[0].body) === JSON.stringify({id:src.id}),'Save Swap: picking a save posts /api/swap_cars {id} once');
    // 2026-12-05, the owner: no car pictures; what the save holds as numbers, grouped (money, cars & garages, Lucia, Jason, progress)
    check(box && deep(box).includes('What this save holds') && box.querySelectorAll('.ss-box').length === 5 && !box.querySelectorAll('.pic-tile').length && deep(box).includes('1,250,000') && deep(box).includes('Lucia') && deep(box).includes('Jason'),'Save Swap: the picked save shows what it holds as numbers in 5 groups, no car pictures');
    check(!box.querySelector('.ss-cut'),'Save Swap: a save with 40 cars or fewer has no "past 40" note');
    // 0.8.5e (the owner swapped a 43-car save onto 2 accounts): the cars past the 40th, by name, and what to do
    const src2 = D.swapSources().items[1], cars2 = D.swapCars(src2.id);
    cars2.summary.garage = {...cars2.summary.garage, cars:43, limit:40, cut:3, cutNames:['Montagne XL','Paragon','Schutzen']};
    const fetch1 = r4.sandbox.fetch;
    r4.sandbox.fetch = async(url,options = {})=>url === '/api/swap_cars' && JSON.parse(options.body || '{}').id === src2.id ? {ok:true,json:async()=>JSON.parse(JSON.stringify(cars2))} : fetch1(url,options);
    const radio2 = r4.root.querySelectorAll('input').find(i=>i.attrs['data-swap'] === src2.id); radio2.checked = true; r4.dispatch('change', radio2); await flush(); await flush();
    { const w = r4.root.querySelector('.swap-sum .ss-cut');
      check(w && deep(w).includes('the game keeps only the first 40') && deep(w).includes('Montagne XL, Paragon, Schutzen') && deep(w).includes('Remove on 3 other cars'),
        'Save Swap: a 43-car save says the game keeps only the first 40, names the 3 cars past it, and says to Remove 3 after the swap'); } }
  // a name that is markup shows as text everywhere
  { const evil = JSON.parse(JSON.stringify(vehicles)); evil.items[0].name = '<img src=x onerror=alert(1)>';
    evil.items[1].credit = null; evil.items[2].pic = '../x';   // no credit, no picture; a stem off the route's rule, no picture
    const r2 = createHarness(false); await flush();
    r2.sandbox.fetch = async(url,options = {})=>options.method === 'POST' ? {ok:true,json:async()=>JSON.parse(JSON.stringify(evil))} : {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    await r2.timeouts.pop().fn(); r2.click('[data-action="edCat"][data-cat="vehicles"]'); await flush();
    r2.click('[data-action="scOpen"]'); await flush();   // 0.8.5: the whole list shows in Add car
    check(!r2.root.querySelector('img') && r2.root.innerHTML.includes('&lt;img src=x'),'A catalog name with markup renders escaped');
    const tileOf = id => r2.root.querySelectorAll('.sc-opt').find(t=>t.attrs['data-id'] === id);
    check(!tileOf('avarus').querySelector('image') && !tileOf('avarus').querySelector('.pic-credit') && deep(tileOf('avarus')).includes(EN.picNone),'A picture without its credit is not drawn ("No picture yet")');
    check(!tileOf('alvinov1').querySelector('image') && !r2.root.querySelectorAll('image').some(i=>(i.attrs.href || '').includes('..')),'A picture stem off the route\'s rule is not drawn'); }
  console.log('PASS: 0.4.0 catalog (Vehicles phone list and Garage copies, credits, trials, room, search, Weapons parts & finish, saved Outfits, Clothing by name, Tattoos, Test mode, About, Done hint, real transport shapes).');
}
// 2026-12-10 Outfit studio (Trial): the page part (outfit-studio.js) and its flat stage (outfit-stage.js), loaded into the
// harness beside app.js. The studio decides nothing about writing: Save as preset asks /api/outfit_editor_check and puts the
// look in the Outfit editor's basket, so Prepare sends it as 'outfitEditor'.
async function outfitStudioChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const LANGS = ['en','zh','zh-TW','ja','ko','es','pt-BR','de','fr','ru'];
  const withStudio = h => { for (const f of ['outfit-stage.js','outfit-studio.js']) new vm.Script(fs.readFileSync(path.join(here,f),'utf8'),{filename:f}).runInContext(h.sandbox); return h; };
  { const html = fs.readFileSync(path.join(here,'index.html'),'utf8'), css = fs.readFileSync(path.join(here,'outfit-studio.css'),'utf8');
    check(/<link rel="stylesheet" href="outfit-studio\.css">/.test(html) && html.indexOf('outfit-stage.js') < html.indexOf('outfit-studio.js') && html.indexOf('outfit-studio.js') < html.indexOf('src="app.js"'),'Outfit studio: index.html loads its stylesheet, the stage and the studio before app.js');
    check(!/http|url\(|@import/i.test(css),'Outfit studio: outfit-studio.css has no web address, url( or @import');
    for (const f of ['outfit-stage.js','outfit-studio.js']) { const js = fs.readFileSync(path.join(here,f),'utf8');
      check(!/setTimeout|setInterval|fetch\(|XMLHttpRequest|<img|<image |https?:/.test(js),`Outfit studio: ${f} has no timer, no network and draws no picture itself`); }
    const copy = createHarness().sandbox.UI_COPY, js = fs.readFileSync(path.join(here,'outfit-studio.js'),'utf8') + fs.readFileSync(path.join(here,'outfit-stage.js'),'utf8');
    const keys = [...new Set([...js.matchAll(/\bt[v]?\('(ost[A-Za-z_]+)'/g)].map(m=>m[1]).filter(k=>!k.endsWith('_')))];
    const fam = ['ostPlace_head','ostPlace_face','ostPlace_top','ostPlace_under','ostPlace_hands','ostPlace_legs','ostPlace_feet','ostPlace_extras','ostKind_worn','ostKind_saved','ostKind_game','ostKind_preset','ostWhy_story_garment','ostWhy_stall_locked','ostWhy_unknown_state','ostProb_unknown_state','ostWhy_hideout_watch'];
    const miss = LANGS.flatMap(l=>[...keys, ...fam].filter(k=>typeof copy[l][k] !== 'string' || !copy[l][k]).map(k=>l + ':' + k));
    check(keys.length > 30 && !miss.length,'Outfit studio: every text it uses is there in all 10 languages' + (miss.length ? ' (missing ' + miss.slice(0, 6).join(', ') + ')' : '')); }
  // the demo: the card in Clothing & Outfits, under "New features · Trial", then the studio
  const h = withStudio(createHarness()), EN = h.sandbox.UI_COPY.en, Q = s=>h.root.querySelector(s), QA = s=>h.root.querySelectorAll(s);
  h.scenario('edit'); h.click('[data-action="edCat"][data-cat="clothing"]'); await flush();
  const zone = () => h.doc.getElementById('ost-zone');
  check(zone() && deep(zone()).includes(EN.ostZoneTitle) && deep(zone()).includes(EN.ostName) && zone().querySelector('.trial-chip') && Q('[data-action="ostOpen"]'),'Outfit studio: its own card in Clothing & Outfits, titled New features · Trial, with a Trial chip and an Open button');
  h.click('[data-action="ostOpen"]'); await flush(); await flush();
  const D = h.sandbox.SaveDemoOutfitStudio(0), S = h.sandbox.OutfitStudio._state, look = () => S.look[0].map(x=>x.id);
  const worn = D.looks.find(l=>l.kind === 'worn');
  // 2026-12-10 the owner ("i want real lucia and jason body"): no drawn body any more; without 3D the stage's place is a
  // card with the character's portrait, beside the piece board (8 body places)
  check(Q('.ost') && Q('.ost-stage') && QA('.ost-call').length === 8 && !Q('.ost-svg') && !Q('svg path') && Q('.ost-3d-card .who-face') && !QA('img').length,'Outfit studio: opens with the piece board (8 body places) and the portrait card, no drawn body, beside the picker');
  check(JSON.stringify(look()) === JSON.stringify(worn.kits.map(k=>k[0])) && QA('.ost-look-row').length === worn.kits.length,'Outfit studio: starts with what Lucia wears now');
  check(QA('.ost-card').length === 30 && Q('[data-action="ostMore"]'),'Outfit studio: the picker shows 30 models, then Show more (fast with 2,000 pieces)');
  // 2026-12-11 (review): a studio picture is our own clothes picture, shown whole in a 160x160 square (never cut). One that
  // fails to load becomes the piece's icon with "No picture yet", not a broken box; the studio and the look stay as they are
  { const hrefOf = c => c.querySelector('image')?.attrs.href || '', c0 = QA('.ost-card').find(c=>hrefOf(c)), im = c0 && c0.querySelector('image');
    check(!!im && /^pic\/g\/[a-z0-9_]{1,48}\.webp\?v=/.test(im.attrs.href) && String(im.attrs.width) === '160' && String(im.attrs.height) === '160' && im.attrs.preserveAspectRatio === 'xMidYMid meet' && c0.querySelector('svg').attrs.viewBox === '0 0 160 160' && !c0.querySelector('.ph'),'Outfit studio: a piece picture is shown whole in a 160x160 square', im && im.attrs);
    const href = im.attrs.href, same = QA('.ost-card').filter(c=>hrefOf(c) === href).length, noPic = () => QA('.ost-card').filter(c=>c.querySelector('.ph') && !c.querySelector('image'));
    const before = noPic().length, cards = QA('.ost-card').length, lookBefore = JSON.stringify(look());
    h.dispatch('error', im); await flush(); await flush();
    const after = noPic();
    check(same >= 1 && !QA('.ost-card').some(c=>hrefOf(c) === href) && after.length === before + same && after.every(c=>/^translate\(50 50\) scale\(2\.5\)$/.test(c.querySelector('.ph').attrs.transform || '') && deep(c).includes(EN.picNone)),'Outfit studio: a picture that fails to load becomes the icon with "No picture yet"', {same, before, after:after.length});
    check(!!Q('.ost') && QA('.ost-card').length === cards && JSON.stringify(look()) === lookBefore,'Outfit studio: the failed picture leaves the studio open, with the same cards and the same look'); }
  h.click('[data-action="ostMore"]'); await flush();
  check(QA('.ost-card').length === 60,'Outfit studio: Show more adds the next 30');
  check(QA('.ost-tab').length === D.places.filter(p=>D.models.some(m=>m.place === p.id)).length + 1 && QA('.ost-tab').some(b=>(b.attrs.class || '').includes('looks')),'Outfit studio: one tab per body place that holds pieces, and a Full outfits tab');
  // search, then nothing found
  { const q = Q('#ost-q'); q.value = 'zzzz-nothing'; h.dispatch('input', q); await flush();
    check(Q('.ost-none') && deep(Q('.ost-none')).includes(EN.ostNoneTitle) && Q('[data-action="ostReset"]'),'Outfit studio: a search with no match says Nothing found, with Clear filters');
    h.click('[data-action="ostReset"]'); await flush();
    check(QA('.ost-card').length === 30 && !Q('.ost-none'),'Outfit studio: Clear filters brings the pieces back'); }
  // one piece per wardrobe slot: a second top swaps the first
  { const top0 = worn.kits.map(k=>k[0]).find(id=>D.models.some(m=>m.slot === '025dd593' && m.v.some(v=>v.id === id)));
    const other = D.models.find(m=>m.slot === '025dd593' && m.v.some(v=>!v.why) && !m.v.some(v=>v.id === top0)), v2 = other.v.find(v=>!v.why);
    const find = async (m, id) => { h.click(`[data-action="ostTab"][data-tab="${m.place}"]`); await flush(); const q = Q('#ost-q'); q.value = m.name; h.dispatch('input', q); await flush();
      return h.root.querySelectorAll('[data-action="ostPut"]').find(e=>e.attrs['data-id'] === id); };
    const el = await find(other, v2.id);
    h.dispatch('click', el); await flush();
    check(top0 && look().includes(v2.id) && !look().includes(top0) && look().length === worn.kits.length,'Outfit studio: a second top replaces the first (one piece per wardrobe slot)'); }
  // locked and story pieces are refused with clear text
  { const lk = D.models.flatMap(m=>m.v.map(v=>({m, v}))).find(x=>x.v.why === 'story_garment'), before = look().join();
    h.click(`[data-action="ostTab"][data-tab="${lk.m.place}"]`); await flush(); const q = Q('#ost-q'); q.value = lk.m.name; h.dispatch('input', q); await flush();
    h.dispatch('click', h.root.querySelectorAll('[data-action="ostPut"]').find(e=>e.attrs['data-id'] === lk.v.id)); await flush();
    { const q2 = Q('#ost-q'); q2.value = ''; h.dispatch('input', q2); await flush(); }
    check(look().join() === before && deep(h.doc.getElementById('toasts')).includes(EN.ostWhy_story_garment.replace('{who}', 'Lucia').slice(0, 20)),'Outfit studio: a story piece Lucia does not own is refused, and the page says why'); }
  // Full outfits: one click loads a whole look
  { h.click('[data-action="ostTab"][data-tab="looks"]'); await flush();
    const g = D.looks.find(l=>l.kind === 'game');
    check(QA('.ost-lookcard').length === D.looks.length,'Outfit studio: Full outfits lists the worn, saved, game and preset looks');
    h.click(`[data-action="ostLook"][data-id="${g.id}"]`); await flush();
    check(JSON.stringify(look()) === JSON.stringify(g.kits.map(k=>k[0])) && deep(Q('.ost-lookbox')).includes(g.name),'Outfit studio: a game outfit loads whole, unchanged, and says where it came from'); }
  // Jason
  { h.click('[data-action="ostWho"][data-who="1"]'); await flush(); await flush();
    check((Q('.ost')?.attrs.class || '').includes('who-j') && deep(Q('.ost-fig-who')).includes('Jason') && S.look[1].length > 0,'Outfit studio: Jason has his own stage and look'); 
    h.click('[data-action="ostWho"][data-who="0"]'); await flush(); }
  // the save box: 10 outfit places (never the hidden one), the label list
  { h.click('[data-action="ostSaveOpen"]'); await flush();
    const opts = Q('#ost-slot').children.filter(o=>o.attrs.value);
    check(Q('#ost-slot') && Q('#ost-label') && opts.length === D.slots.length && !opts.some(o=>o.attrs.value === 'a1205245'),'Outfit studio: Save as preset offers the free and used outfit places (not the hidden one) and a name');
    const ids = QA('[id]').map(e=>e.id).filter(Boolean);
    check(new Set(ids).size === ids.length,'Outfit studio: every id on the page is unique');
    check(!deep(h.root).includes('undefined') && !deep(h.root).includes('NaN'),'Outfit studio: no "undefined" or "NaN" in English'); }
  for (const l of LANGS) { h.language(l); await flush();
    const t = deep(Q('.ost'));
    check(Q('.ost') && t.includes(h.sandbox.UI_COPY[l].ostName) && !t.includes('undefined') && !/\{(who|n|name|pos|button|what|code)\}/.test(t),`Outfit studio in ${l}: its texts, no "undefined", no {placeholder} left`); }
  h.language('en'); await flush();

  // real transport: /api/outfit_studio {slot, who}; Save as preset asks /api/outfit_editor_check, then Prepare sends outfitEditor
  { const sent = [], st = h.sandbox.SaveDemo.create('test_mode').state; let probs = [];
    const r = withStudio(createHarness(false)); await flush();
    r.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
        if (url === '/api/outfit_editor_check' && probs === 'fail') return {ok:false,json:async()=>({error:'outfit_refused',detail:'Outfit editor (outfit lucia:563e915a): Piece ' + body.edit.lucia.slots[Object.keys(body.edit.lucia.slots)[0]].kits[0][0] + ' is not owned.'})};
        return {ok:true,json:async()=>url === '/api/outfit_studio' ? JSON.parse(JSON.stringify(r.sandbox.SaveDemoOutfitStudio(body.who))) : url === '/api/outfit_editor_check' ? {problems:{lucia:{[Object.keys(body.edit.lucia.slots)[0]]:probs}}} : url === '/api/patch' ? {job:'job1'} : url === '/api/catalog' ? JSON.parse(JSON.stringify(r.sandbox.SaveDemo.catalog(body.kind,body.inv,'test_mode',st.policy))) : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(st))}; };
    await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="clothing"]'); await flush();
    r.click('[data-action="ostOpen"]'); await flush(); await flush(); await flush();
    const call = sent.filter(x=>x.url === '/api/outfit_studio');
    check(call.length === 1 && call[0].body.who === 0 && typeof call[0].body.slot === 'string' && call[0].body.slot && r.root.querySelector('.ost-card'),'Outfit studio (real transport): one POST /api/outfit_studio {slot, who: 0}; the picker fills from it');
    const RS = r.sandbox.OutfitStudio._state, D0 = r.sandbox.SaveDemoOutfitStudio(0), slot = D0.slots[0].slot;
    const pickSlot = async v => { const s = r.root.querySelector('#ost-slot'); s.value = v; r.dispatch('change', s); await flush(); };
    r.click('[data-action="ostSaveOpen"]'); await flush(); await pickSlot(slot);
    probs = ['unknown_state']; r.click('[data-action="ostSaveGo"]'); await flush(); await flush();
    check(deep(r.root.querySelector('.ost')).includes(r.sandbox.UI_COPY.en.ostProb_unknown_state) && !sent.some(x=>x.url === '/api/patch'),'Outfit studio: when the Outfit editor check finds a problem, it says so in words and adds nothing');
    probs = 'fail'; r.click('[data-action="ostSaveGo"]'); await flush(); await flush();
    const first = RS.look[0][0].id, nm = r.sandbox.SaveDemoOutfitStudio(0).models.flatMap(m=>m.v).find(v=>v.id === first)?.name;
    check(nm && deep(r.root.querySelector('.ost')).includes(nm + ' (' + first + ')'),'Outfit studio: a refusal from the engine names the piece, not only its code');
    probs = []; r.click('[data-action="ostSaveGo"]'); await flush(); await flush();
    const ck = sent.filter(x=>x.url === '/api/outfit_editor_check').at(-1), want = {lucia:{slots:{[slot]:{kits:RS.look[0].map(x=>[x.id, x.state]),label:ck.body.edit.lucia.slots[slot].label}}}};
    check(JSON.stringify(ck.body.edit) === JSON.stringify(want) && /^[0-9a-f]{8}$/.test(want.lucia.slots[slot].label),'Outfit studio: Save as preset posts the look to /api/outfit_editor_check as an Outfit editor edit (place, pieces with states, name)');
    check(deep(r.root.querySelector('.ost')).includes('Checked and added to your changes'),'Outfit studio: a clean check says it is in your changes');
    r.click('[data-action="patch"]'); await flush(); await flush();
    const pb = sent.filter(x=>x.url === '/api/patch').at(-1);
    check(pb && JSON.stringify(pb.body.outfitEditor) === JSON.stringify(want),'Outfit studio: Prepare changes sends the look as outfitEditor, the Outfit editor\'s own path (no new save writing)'); }
  console.log('PASS: Outfit studio (Trial): card in New features · Trial, flat stage, picker by body place with paging and search, one piece per wardrobe slot, story pieces refused, full outfits, Lucia and Jason, 10 languages, Save as preset through the Outfit editor check and Prepare.');

  // 2026-12-11 review of 0.8.9. A real-transport page whose answers each check sets: studio(who, slot) is
  // /api/outfit_studio's answer; hold(url, body) true keeps that request waiting until its go() (in held); the wardrobe
  // list is the demo's (it has story pieces and hideout watches); a second normal save, SARC0002, has SARC0001's rows.
  const tvx = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k)=>k in v ? String(v[k]) : m);
  const WL = JSON.parse(JSON.stringify(h.sandbox.SaveDemo.wardrobe(0, h.sandbox.SaveDemo.create('clothing_names').state)));
  const demoStudio = who => JSON.parse(JSON.stringify(h.sandbox.SaveDemoOutfitStudio(who)));
  const real = async ({studio = demoStudio, hold = ()=>false, oeCheck = body=>({problems:{lucia:Object.fromEntries(Object.keys(body.edit.lucia.slots).map(k=>[k, []]))}}), setup = ()=>{}} = {}) => {
    const sent = [], held = [], st = JSON.parse(JSON.stringify(h.sandbox.SaveDemo.create('test_mode').state)), A = st.slots[0].file, B = 'sdimg_SAVEDATASARC0002';
    st.slots.find(s=>s.file === B).items = JSON.parse(JSON.stringify(st.slots[0].items));
    setup(st, A);   // wave 3a: the engine state the page first reads (a save already prepared: restart or reload)
    const r = withStudio(createHarness(false)); await flush();
    const answer = (url, body) => url === '/api/outfit_studio' ? studio(body.who, body.slot) : url === '/api/wardrobe_list' ? {items:body.inv === 0 ? JSON.parse(JSON.stringify(WL)) : []}
      : url === '/api/outfit_editor_check' ? oeCheck(body) : url === '/api/patch' ? {job:'job1'} : url === '/api/catalog' ? JSON.parse(JSON.stringify(r.sandbox.SaveDemo.catalog(body.kind, body.inv, 'test_mode', st.policy))) : {};
    r.sandbox.fetch = async(url, options = {}) => {
      if (options.method !== 'POST') return {ok:true, json:async()=>JSON.parse(JSON.stringify(st))};
      const body = JSON.parse(options.body || '{}'), res = () => { const a = answer(url, body); return {ok:!a?.error, json:async()=>a}; };
      sent.push({url, body});
      return hold(url, body) ? new Promise(go=>held.push({url, body, go:()=>go(res())})) : res(); };
    await r.timeouts.pop().fn(); await flush();
    const posts = u => sent.filter(p=>p.url === u);
    return {r, sent, held, st, A, B, posts, S:r.sandbox.OutfitStudio._state, Q:s=>r.root.querySelector(s), QA:s=>r.root.querySelectorAll(s),
      act:async(action, attrs = {}) => { r.dispatch('click', new Element('button', {'data-action':action, ...attrs}, r.doc)); await flush(); await flush(); },
      poll:async() => { await r.timeouts.pop().fn(); await flush(); await flush(); },
      open:async() => { r.click('[data-action="edCat"][data-cat="clothing"]'); await flush(); r.click('[data-action="ostOpen"]'); await flush(); await flush(); await flush(); },
      tryOn:async id => { r.click('[data-action="ostTab"][data-tab="looks"]'); await flush(); r.dispatch('click', r.root.querySelectorAll('[data-action="ostLook"]').find(e=>e.attrs['data-id'] === id)); await flush(); },
      wear:async() => { r.click('[data-action="ostWear"]'); for (let k = 0; k < 4; k++) await flush(); },
      tick:async i => { r.dispatch('change', new Element('input', {'data-ward':'0:' + i, checked:''}, r.doc)); await flush(); },
      prepare:async() => { const n = posts('/api/patch').length; r.click('[data-action="patch"]'); await flush(); await flush(); const b = posts('/api/patch').length > n ? posts('/api/patch').at(-1).body : null;
        const ch = b?.changes || []; return {body:b, pick:ch.find(c=>c.src === 'wardrobe' && c.inv === 0)?.pick || [], pieces:ch.find(c=>c.src === 'preset' && c.inv === 0)?.pieces || []}; },
      msg:() => deep(r.root.querySelector('.ost-lookbox .oe-check'))};
  };
  // pieces of the demo wardrobe list as studio models: an unowned story piece, an unowned hideout watch, plain unowned pieces
  const SP = WL.find(x=>x.story && !x.owned && !x.locked && !x.worn && !x.dropped), WP = WL.find(x=>x.watch && !x.owned && !x.story && !x.locked && !x.worn);
  const plain = WL.filter(x=>!x.story && !x.watch && !x.owned && !x.locked && !x.worn && !x.dropped && x.i < 2060 && x.slot !== SP.slot && x.slot !== WP.slot);
  const P1 = plain[0], P2 = plain.find(x=>x.slot !== P1.slot);
  const model = (x, v = {}) => ({key:'rv' + x.i, name:'Review piece ' + x.i, type:'Piece', slot:x.slot, place:'top', pic:null,
    v:[{i:x.i, id:x.item, state:'44e21c90', name:'Review piece ' + x.i, tone:'Black', colour:1, owned:!!x.owned, worn:false, story:!!x.story, trial:false, why:null, ...v}]});
  const withLook = (kits, models) => (who, slot) => { const D = demoStudio(who); if (who === 0) { D.models.push(...models); D.looks.push({id:'nRv', name:'Bird in the Hand', kind:'game', kits:kits.map(x=>[x.item, '44e21c90']), pic:null}); } return D; };
  const storyM = model(SP, {story:true, why:'story_garment'}), watchM = model(WP, {watch:true, why:'hideout_watch'});
  // A (save-safety-1): Try on a game look, Wear it now: no unowned story piece and no hideout watch is picked or worn
  { const t = await real({studio:withLook([SP, WP, P1, P2], [storyM, watchM, model(P1), model(P2)])});
    await t.open(); await t.tryOn('nRv');
    const row = x => t.QA('.ost-look-row').find(li=>deep(li).includes('Review piece ' + x.i + ' '));
    check(t.S.look[0].length === 4 && deep(row(SP)).includes(EN.ostStory) && deep(row(WP)).includes(EN.ostWatch) && !row(P1).querySelector('.tag') && !row(P2).querySelector('.tag'),
      'Outfit studio (review): after Try on, the look panel tags the unowned story piece (Story) and the hideout watch (Hideout watch) that Wear it now leaves out');
    await t.wear();
    const m = t.msg(), p = await t.prepare();
    check(m.includes(tvx(EN.ostWearDone, {n:2, button:EN.generate})) && m.includes(tvx(EN.ostWearStory, {n:1})) && m.includes(tvx(EN.ostWearWatch, {n:1})),
      'Outfit studio (review): after Wear it now the message says 2 pieces go on, and that 1 story piece and 1 hideout watch were left out, and why');
    check(p.body && [P1, P2].every(x=>p.pick.includes(x.i) && p.pieces.includes(x.item)) && ![SP, WP].some(x=>p.pick.includes(x.i) || p.pieces.includes(x.item)),
      'Outfit studio (review): Try on a game look, Wear it now, Prepare: no wardrobe pick and no worn piece for the unowned story piece or hideout watch; the other pieces are there'); }
  { const t = await real({studio:withLook([SP, WP], [storyM, watchM])}); await t.open(); await t.tryOn('nRv');
    check(t.S.look[0].length === 2 && t.Q('[data-action="ostWear"]')?.disabled, 'Outfit studio (review): Wear it now is off when no piece of the look is left to wear'); }
  // a story piece ticked by hand in Clothing stays the user's own pick; a hideout watch the studio does not mark (an older
  // engine) is left out by the page's own Clothing rule, and worn once the user ticks it by hand
  { const t = await real({studio:withLook([SP, WP, P1], [storyM, model(WP), model(P1)])});
    await t.open(); await t.tick(SP.i); await t.tryOn('nRv'); await t.wear();
    const m = t.msg(); await t.tick(WP.i); await t.wear();
    const p = await t.prepare();
    check(m.includes(tvx(EN.ostWearDone, {n:1, button:EN.generate})) && m.includes(tvx(EN.ostWearStory, {n:1})) && m.includes(tvx(EN.ostWearWatch, {n:1})),
      'Outfit studio (review): Wear it now leaves out a hideout watch the Clothing list marks, even when the studio data does not');
    check(p.pick.includes(SP.i) && !p.pieces.includes(SP.item) && p.pick.includes(WP.i) && p.pieces.includes(WP.item) && p.pick.includes(P1.i) && p.pieces.includes(P1.item),
      'Outfit studio (review): a story piece ticked by hand in Clothing stays the user\'s own pick; a watch ticked by hand may be worn'); }
  // 2026-12-11 repair: the same Clothing rule for a story piece the studio does not mark (an older engine): left out
  { const t = await real({studio:withLook([SP, P1], [model(SP, {story:false}), model(P1)])});
    await t.open(); await t.tryOn('nRv'); await t.wear();
    const m = t.msg(), p = await t.prepare();
    check(m.includes(tvx(EN.ostWearDone, {n:1, button:EN.generate})) && m.includes(tvx(EN.ostWearStory, {n:1})) && !p.pick.includes(SP.i) && !p.pieces.includes(SP.item) && p.pick.includes(P1.i) && p.pieces.includes(P1.item),
      'Outfit studio (review): Wear it now leaves out a story piece the Clothing list marks, even when the studio data does not', [m, p.pick, p.pieces]); }
  // B (save-safety-2): hideout watches in the studio data (the demo mirrors the engine): tag, reason, and Save as preset
  // refuses a look holding an unowned story piece or hideout watch before the engine is asked
  { const D0 = h.sandbox.SaveDemoOutfitStudio(0), D1 = h.sandbox.SaveDemoOutfitStudio(1), all = D => D.models.flatMap(m=>m.v.map(v=>({m, v})));
    const wv = all(D0).find(x=>x.v.watch && !x.v.owned);
    check(wv && wv.v.why === 'hideout_watch' && all(D0).filter(x=>x.v.watch).length === 3 && all(D1).some(x=>x.v.watch && !x.v.owned && x.v.why === 'story_garment') && all(D1).some(x=>x.v.watch && x.v.why === 'hideout_watch') && !all(D0).some(x=>x.v.watch && x.v.owned && x.v.why),
      'Outfit studio (review): the demo marks hideout watches (watch: true) and gives an unowned one why hideout_watch (a story reason wins), like the engine');
    check(LANGS.every(l=>typeof h.sandbox.UI_COPY[l].ostWhy_hideout_watch === 'string' && h.sandbox.UI_COPY[l].ostWhy_hideout_watch.length > 10), 'Outfit studio (review): the hideout watch reason is there in all 10 languages');
    if (wv) { const before = look().join();
      h.click(`[data-action="ostTab"][data-tab="${wv.m.place}"]`); await flush(); const q = Q('#ost-q'); q.value = wv.m.name; h.dispatch('input', q); await flush();
      h.dispatch('click', QA('[data-action="ostPut"]').find(e=>e.attrs['data-id'] === wv.v.id)); await flush();
      const card = QA('.ost-card').find(c=>deep(c).includes(wv.m.name));
      check(look().join() === before && deep(h.doc.getElementById('toasts')).includes(EN.ostWhy_hideout_watch) && card && deep(card.querySelector('.ost-card-marks')).includes(EN.ostWatch),
        'Outfit studio (review): an unowned hideout watch card has the Hideout watch tag, and a click is refused with its reason');
      { const q2 = Q('#ost-q'); q2.value = ''; h.dispatch('input', q2); await flush(); } } }
  { const t = await real({studio:withLook([SP, WP, P1], [storyM, watchM, model(P1)])});
    await t.open(); await t.tryOn('nRv'); t.r.click('[data-action="ostSaveOpen"]'); await flush();
    t.r.click('[data-action="ostSaveGo"]'); await flush(); await flush();
    const m = t.msg(), p = await t.prepare();
    check(!t.posts('/api/outfit_editor_check').length && m.includes(tvx(EN.ostTakeOff, {list:`Review piece ${SP.i}, Review piece ${WP.i}`, who:'Lucia'})) && !t.S.check && !p.body?.outfitEditor,
      'Outfit studio (review): Save as preset of a look with an unowned story piece and hideout watch is refused before the engine is asked; the message names them and says to take them off'); }
  // the engine's refusal of a hideout watch (studio data without the watch mark) takes the story_garment path: the piece named
  { const t = await real({studio:withLook([WP, P1], [model(WP), model(P1)]),
      oeCheck:() => ({error:'outfit_refused', detail:`Outfit editor (outfit lucia:563e915a): Piece ${WP.item} (Watch) is a hideout watch this character does not own yet. Take it off this outfit first.`})});
    await t.open(); await t.tryOn('nRv'); t.r.click('[data-action="ostSaveOpen"]'); await flush();
    t.r.click('[data-action="ostSaveGo"]'); await flush(); await flush();
    check(t.posts('/api/outfit_editor_check').length === 1 && t.msg().includes(`Review piece ${WP.i} (${WP.item})`) && !t.S.check, 'Outfit studio (review): the engine\'s hideout watch refusal names the piece, as a story piece\'s does'); }
  // C (save-safety-3): Wear it now goes on top of the current outfit; the worn pieces that stay on are named, under the
  // buttons before pressing and in the message after it; a look that covers every worn slot names none
  { const [W0, W1, W2] = [0, 20, 40].map(i=>WL.find(x=>x.i === i)), cover = s => WL.find(x=>x.slot === s && !x.owned && !x.story && !x.watch && !x.locked && !x.worn && !x.dropped);
    const A1 = cover(W0.slot), A2 = cover(W1.slot), A3 = cover(W2.slot), P3 = plain.find(x=>![W0, W1, W2].some(w=>w.slot === x.slot)), kits = list => list.map(x=>[x.item, '44e21c90']);
    const studio = (who, slot) => { const D = demoStudio(who); if (who === 0) { D.models.push(...[W0, W1, W2].map(x=>model(x, {owned:true, worn:true})), model(A1), model(A2), model(A3), model(P3));
      D.looks = [{id:'worn', name:'Wearing now', kind:'worn', kits:kits([W0, W1, W2]), pic:null}, ...D.looks.filter(l=>l.kind !== 'worn'),
        {id:'nPart', name:'Part look', kind:'game', kits:kits([A1, P3]), pic:null}, {id:'nFull', name:'Full look', kind:'game', kits:kits([A1, A2, A3]), pic:null}]; } return D; };
    const t = await real({studio}), SO = EN.ostStaysOn || 'ostStaysOn {list}', head = SO.split('{list}')[0];
    const want = tvx(SO, {list:`Review piece ${W1.i}, Review piece ${W2.i}`, wear:EN.ostWear, save:EN.ostSave});
    await t.open();
    check(t.S.look[0].length === 3 && !deep(t.Q('.ost-lookbox')).includes(head), 'Outfit studio (review): the outfit worn now, as the look, names nothing that stays on');
    await t.tryOn('nPart');
    check(t.Q('.ost-stays') && deep(t.Q('.ost-stays')).includes(want), 'Outfit studio (review): before Wear it now, the look panel names both worn pieces whose slots the look does not use (they stay on)');
    await t.wear();
    check(t.msg().includes(want) && !t.Q('.ost-stays'), 'Outfit studio (review): after Wear it now, the message names the worn pieces that stay on (once, not again under the buttons)');
    await t.tryOn('nFull');
    check(!t.Q('.ost-stays') && !deep(t.Q('.ost-lookbox')).includes(head), 'Outfit studio (review): a look that covers every worn slot names no piece that stays on');
    await t.wear();
    check(t.msg().includes(tvx(EN.ostWearDone, {n:3, button:EN.generate})) && !t.msg().includes(head), 'Outfit studio (review): Wear it now of a look covering every worn slot says nothing stays on'); }
  // D (page-logic-1, page-logic-2): an answer for save A that comes after the user chose save B is never stored or used for B
  const settle = async () => { for (let k = 0; k < 5; k++) await flush(); };
  { const mark = (who, slot) => { const D = demoStudio(who); D.looks.push({id:'mark', name:'Data of ' + slot, kind:'preset', kits:[], pic:null}); return D; };
    const t = await real({studio:mark, hold:url=>url === '/api/outfit_studio'}), of = () => t.S.data[0]?.d?.looks?.at(-1)?.name;
    const go = async slot => { const x = t.held.find(p=>p.body.slot === slot && !p.done); if (x) { x.done = true; x.go(); } await settle(); };
    await t.open(); await t.act('pickSlot', {'data-value':t.B});
    const asked = t.posts('/api/outfit_studio').map(p=>p.body.slot).join();
    await go(t.A);
    check(asked === [t.A, t.B].join() && t.S.data[0]?.for === t.B && t.S.data[0].loading && !t.S.data[0].d && !deep(t.Q('.ost')).includes('Data of'),
      'Outfit studio (review): the studio data of save A, answered after the user chose save B, is not stored or shown for B');
    await go(t.B);
    check(of() === 'Data of ' + t.B, 'Outfit studio (review): then B\'s own answer fills the studio');
    await t.act('pickSlot', {'data-value':t.A}); await t.act('pickSlot', {'data-value':t.B}); await go(t.B); await go(t.A);
    check(of() === 'Data of ' + t.B && t.S.data[0].for === t.B, 'Outfit studio (review): A\'s late answer never replaces the data of save B (B answered first)'); }
  { let holdOn = false; const t = await real({studio:withLook([P1, P2], [model(P1), model(P2)]), hold:url=>holdOn && url === '/api/outfit_editor_check'});
    await t.open(); await t.tryOn('nRv'); t.r.click('[data-action="ostSaveOpen"]'); await flush();
    holdOn = true; t.r.click('[data-action="ostSaveGo"]'); await flush();
    await t.act('pickSlot', {'data-value':t.B}); await settle();
    t.held[0]?.go(); await settle();
    const p = await t.prepare();
    check(t.posts('/api/outfit_editor_check').length === 1 && !p.body?.outfitEditor && !t.S.check && deep(t.Q('.ost')).includes(String(EN.ostChanged)),
      'Outfit studio (review): Save as preset checked for save A, answered after the user chose save B: nothing goes into B\'s changes, and the page says the save changed'); }
  // 2026-12-11 repair: the same save read again (a new revision) while Save as preset is checked: the answer is for the old
  // data, so nothing goes into the changes and the page says the save changed
  { let holdOn = false; const t = await real({studio:withLook([P1, P2], [model(P1), model(P2)]), hold:url=>holdOn && url === '/api/outfit_editor_check'});
    await t.open(); await t.tryOn('nRv'); t.r.click('[data-action="ostSaveOpen"]'); await flush();
    holdOn = true; t.r.click('[data-action="ostSaveGo"]'); await flush();
    const sl = t.st.slots.find(s=>s.file === t.A); sl.revision = String(Number(sl.revision) + 1); await t.poll(); await settle();
    t.held[0]?.go(); await settle();
    const p = await t.prepare();
    check(t.posts('/api/outfit_editor_check').length === 1 && t.held.length === 1 && !p.body?.outfitEditor && !t.S.check && deep(t.Q('.ost')).includes(String(EN.ostChanged)),
      'Outfit studio (review): Save as preset checked before the same save was read again (a new revision): nothing goes into the changes, and the page says the save changed', [t.held.length, p.body?.outfitEditor]); }
  { let holdOn = false; const t = await real({studio:withLook([P1, P2], [model(P1), model(P2)]), hold:(url, body)=>holdOn && url === '/api/wardrobe_list' && body.inv === 0 && body.slot !== 'sdimg_SAVEDATASARC0002'});
    await t.act('pickSlot', {'data-value':t.B}); t.r.click('[data-action="edCat"][data-cat="clothing"]'); await settle();   // B's Clothing list is there
    await t.act('wardWho', {'data-who':'1'}); await t.act('pickSlot', {'data-value':t.A}); await settle();
    t.r.click('[data-action="ostOpen"]'); await settle(); await t.tryOn('nRv');
    holdOn = true; t.r.click('[data-action="ostWear"]'); await settle();
    const waiting = t.held.filter(p=>p.url === '/api/wardrobe_list').length;
    await t.act('pickSlot', {'data-value':t.B}); await settle();
    for (const x of t.held) x.go(); await settle();
    const p = await t.prepare();
    check(waiting === 1 && !p.pick.length && !p.pieces.length && t.msg().includes(String(EN.ostChanged)),
      'Outfit studio (review): Wear it now for save A, whose Clothing list came after the user chose save B: nothing goes into B\'s changes, and the page says the save changed'); }
  // E (page-logic-3): the save is read again (a new revision after Prepare): the studio asks for its data again and stays
  // open; the outfit place just written is not offered as free again
  { let used = false; const t = await real({studio:(who, slot) => { const D = demoStudio(who); if (used && who === 0) D.slots[0] = {...D.slots[0], empty:false, name:'Outfit', pieces:4}; return D; }});
    await t.open(); t.r.click('[data-action="ostSaveOpen"]'); await flush();
    const first = t.S.data[0].d.slots[0], free = tvx(EN.ostSlotFree, {pos:first.pos}), label = () => deep(t.Q('#ost-slot')?.children.find(o=>o.attrs.value === first.slot));
    const s0 = t.Q('#ost-slot'); s0.value = first.slot; t.r.dispatch('change', s0); await flush();
    const was = label(); t.r.click('[data-action="ostSaveGo"]'); await settle();
    const p = await t.prepare();
    used = true; t.st.slots[0].revision = String(Number(t.st.slots[0].revision) + 1); await t.poll(); await settle();
    t.r.click('[data-action="ostSaveOpen"]'); await flush();
    check(first.empty && was.includes(free) && p.body?.outfitEditor && t.posts('/api/outfit_studio').length === 2 && t.S.open && t.Q('.ost-lookbox') && label().trim() && !label().includes(free),
      'Outfit studio (review): after Prepare and a new revision of the save, the studio asks for its data again, stays open, and the place just written is no longer offered as free'); }
  // E, as the engine really does it (2026-12-11 repair, page-logic-3): Prepare keeps the save's revision and items (only
  // modified, changes and editedAt change) and /api/outfit_studio still answers with the downloaded save. After "Change, then
  // prepare again" the place just written is shown as the look in the changes, is not the default pick, and a second look
  // goes into another place: both looks go up
  { const t = await real();
    await t.open(); t.r.click('[data-action="ostSaveOpen"]'); await flush();
    const first = t.Q('#ost-slot')?.value, fs0 = t.S.data[0].d.slots.find(s=>s.slot === first), label = () => deep(t.Q('#ost-slot')?.children.find(o=>o.attrs.value === first));
    t.r.click('[data-action="ostSaveGo"]'); await settle();
    const p1 = await t.prepare(), look1 = p1.body?.outfitEditor?.lucia?.slots?.[first];
    const sl = t.st.slots.find(s=>s.file === t.A), rev = sl.revision, items = JSON.stringify(sl.items);
    Object.assign(sl, {modified:true, changes:[{kind:'outfit_editor', from:0, to:1}], editedAt:1795500000}); t.st.readyToUpload = true;
    await t.poll(); await settle();
    const up = !!t.Q('[data-action="editAgain"]');
    await t.act('editAgain'); await settle();
    if (!t.Q('[data-action="ostSaveOpen"]')) { t.r.click('[data-action="edCat"][data-cat="clothing"]'); await settle(); }
    t.r.click('[data-action="ostSaveOpen"]'); await flush();
    const now = label(), pick = t.Q('#ost-slot')?.value, mine = tvx(EN.ostSlotMine || 'ostSlotMine', {pos:fs0?.pos, name:'Outfit', n:look1?.kits?.length});
    check(fs0?.empty && look1?.kits?.length === 4 && up && sl.revision === rev && JSON.stringify(sl.items) === items && t.posts('/api/outfit_studio').length === 1 && t.S.open,
      'Outfit studio (review): a Prepare as the engine does it (same revision and items, the studio not asked again, the studio stays open)', [fs0, look1, up, t.posts('/api/outfit_studio').length]);
    check(now.includes(mine) && !now.includes(tvx(EN.ostSlotFree, {pos:fs0?.pos})) && pick && pick !== first,
      'Outfit studio (review): after Prepare and "Change, then prepare again", the place just written shows the look in your changes, is not offered as free and is not the default pick', [now, pick, first]);
    await t.act('ostClear'); const D0 = t.S.data[0].d, m = D0.models.find(mm=>mm.v.some(v=>!v.why && !v.story && !v.watch && !v.owned)), v = m.v.find(x=>!x.why && !x.story && !x.watch && !x.owned);
    await t.act('ostPut', {'data-key':m.key, 'data-id':v.id}); t.r.click('[data-action="ostSaveOpen"]'); await flush();
    const second = t.Q('#ost-slot')?.value; t.r.click('[data-action="ostSaveGo"]'); await settle();
    const p2 = await t.prepare(), sent2 = p2.body?.outfitEditor?.lucia?.slots || {};
    check(second && second !== first && JSON.stringify(sent2[first]) === JSON.stringify(look1) && JSON.stringify(sent2[second]?.kits) === JSON.stringify([[v.id, v.state]]),
      'Outfit studio (review): a second look saved after Prepare goes into another place; Prepare again sends both looks (the first one is not replaced)', [first, second, sent2]);
    const ph = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(x=>x[1]).sort().join();
    check(LANGS.every(l=>typeof h.sandbox.UI_COPY[l].ostSlotMine === 'string' && ph(h.sandbox.UI_COPY[l].ostSlotMine) === 'n,name,pos'), 'Outfit studio (review): the "in your changes" place text is there in all 10 languages, with {pos}, {name} and {n}'); }
  // F (wave 3a, finding page-engine F1): the picks are emptied on another save and back, and when the page opens while the
  // engine already holds a save prepared (restart, reload), but Prepare starts from the downloaded save. The page then says
  // so: on the edit page under the save picker, in the Review line before Prepare, and in the studio's Save as preset box.
  // Engine shapes as measured on real saves: Prepare keeps revision and items; modified, changes and editedAt change;
  // Restore original gives modified false, changes [] and no editedAt; after a restart the changes list is [].
  const PW = l => h.sandbox.UI_COPY[l];
  { const ph = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(x=>x[1]).sort().join();
    check(LANGS.every(l=>['pwHead','pwHeadList','pwBody','pwPocket'].every(k=>typeof PW(l)[k] === 'string' && PW(l)[k].length > 1) && ph(PW(l).pwHead) === '' && ph(PW(l).pwHeadList) === 'list' && ph(PW(l).pwBody) === 'button' && ph(PW(l).pwPocket) === ''),
      'Prepared-changes warning: its texts are there in all 10 languages, with {list} and {button} where they belong'); }
  // 0.9.3: "Take all off" while the save box is open, then "Check and add to changes": the page says why nothing is saved
  { const t = await real();
    await t.open(); await t.act('ostSaveOpen'); await t.act('ostClear');
    const asked = t.posts('/api/outfit_editor_check').length; t.r.click('[data-action="ostSaveGo"]'); await settle();
    check(t.Q('.ost-save') && t.msg().includes(EN.ostEmptyLook) && t.posts('/api/outfit_editor_check').length === asked && !t.S.check?.busy,
      'Outfit studio: after "Take all off" the button of the save box says that nothing is on yet, and asks the editor nothing', [t.msg()]); }
  const unprepB = st => { const b = st.slots.find(s=>s.file === 'sdimg_SAVEDATASARC0002'); Object.assign(b, {modified:false, changes:[]}); delete b.editedAt; };   // the demo's B waits with a Save Swap
  const pwHere = t => ({page:t.Q('#picks-warn') ? deep(t.Q('#picks-warn')) : '', review:t.Q('#picks-warn-review') ? deep(t.Q('#picks-warn-review')) : '', box:t.Q('.ost-picks-warn') ? deep(t.Q('.ost-picks-warn')) : ''});
  const pwBody = tvx(EN.pwBody, {button:EN.generate}), BANK = 'inv:0:329', JCASH = 'inv:1:303';   // the demo save's bank and Jason's cash rows
  // Prepare on save A (a look and a bank amount), "Change, then prepare again" (no warning), another save (no warning), back
  // to A: the warning names the earlier changes and stays after a new pick; the next successful Prepare (new editedAt) ends it
  { const t = await real({setup:unprepB});
    await t.open(); await t.act('ostSaveOpen'); t.r.click('[data-action="ostSaveGo"]'); await settle();
    await t.act('rowMax', {'data-key':BANK});
    const p1 = await t.prepare(), sl = t.st.slots.find(s=>s.file === t.A);
    Object.assign(sl, {modified:true, changes:[{kind:'bank', from:5000, to:999999999}, {kind:'outfit_editor', from:0, to:1}], editedAt:1795500000}); t.st.readyToUpload = true;
    t.st.job = {...t.st.job, id:2, kind:'patch', status:'done', stage:'ready_to_upload'};
    await t.poll(); await settle();
    await t.act('editAgain'); await settle(); await t.act('ostSaveOpen');
    const same = pwHere(t);
    check(p1.body?.outfitEditor && p1.body.changes.some(c=>c.idx === 329) && t.Q('[data-action="patch"]') && t.Q('.ost-save') && !same.page && !same.review && !same.box,
      'Prepared-changes warning: same save, "Change, then prepare again" (the picks are kept): no warning on the page, in Review or in the save box', same);
    await t.act('pickSlot', {'data-value':t.B}); await settle(); await t.act('ostSaveOpen');
    const onB = pwHere(t);
    check(t.Q('.ost-save') && !onB.page && !onB.review && !onB.box, 'Prepared-changes warning: on another save that is not prepared, no warning', onB);
    await t.act('pickSlot', {'data-value':t.A}); await settle(); await t.act('ostSaveOpen');
    const back = pwHere(t), head = tvx(EN.pwHeadList, {list:`${EN.bank}, ${EN.kindPresets}`}), next = el => el?.parent ? el.parent.children[el.parent.children.indexOf(el) + 1] : null;
    check(back.page.includes(head) && back.page.includes(pwBody) && deep(t.Q('#picks-warn')?.querySelector('strong')).includes(head) && next(t.Q('.pickers')) === t.Q('#picks-warn'),
      'Prepared-changes warning: Prepare, another save, back: under the save picker the page says this save already has prepared changes, names them (bank, saved outfits) and says the next Prepare replaces them', back.page);
    check(back.review.includes(head) && back.review.includes(pwBody) && t.Q('#picks-warn-review').parent?.matches('.action-bar') && next(t.Q('#picks-warn-review'))?.matches('.review') && t.Q('.action-bar [data-action="patch"]'),
      'Prepared-changes warning: the same words in the Review line, right before Prepare changes', back.review);
    check(back.box.includes(head) && back.box.includes(pwBody) && t.Q('.ost-save .ost-picks-warn'), 'Prepared-changes warning: the studio\'s Save as preset box says it too', back.box);
    await t.act('pickSlot', {'data-value':t.B}); await settle(); await t.act('ostSaveOpen');
    const onB2 = pwHere(t), boxB = !!t.Q('.ost-save');
    await t.act('pickSlot', {'data-value':t.A}); await settle(); await t.act('ostSaveOpen');
    check(back.page && boxB && !onB2.page && !onB2.review && !onB2.box && pwHere(t).page.includes(head), 'Prepared-changes warning: another save ends it there (and save A says it again on the way back)', onB2);
    const off = !!t.Q('[data-action="patch"]')?.disabled; await t.act('rowMax', {'data-key':JCASH});
    const picked = pwHere(t);
    check(off && !t.Q('[data-action="patch"]').disabled && picked.page.includes(head) && picked.review.includes(head) && picked.box.includes(head), 'Prepared-changes warning: it stays after a new pick (Prepare is on again)', picked);
    for (const l of LANGS) { t.r.language(l); await flush();
      const w = pwHere(t), T = PW(l), want = tvx(T.pwHeadList, {list:`${T.bank}, ${T.kindPresets}`});
      check(w.page.includes(want) && w.page.includes(tvx(T.pwBody, {button:T.generate})) && w.review.includes(want) && w.box.includes(want) && !/\{(list|button)\}|undefined/.test(w.page + w.review + w.box),
        `Prepared-changes warning in ${l}: the edit page, Review and the save box, no {placeholder} or "undefined" left`, w); }
    t.r.language('en'); await flush();
    const was = sl.changes; sl.changes = []; await t.poll(); await settle();   // an engine restart the page did not see (no console-less window)
    const rs = pwHere(t); sl.changes = was; await t.poll(); await settle();
    check(rs.page.includes(head) && rs.review.includes(head), 'Prepared-changes warning: an engine restart that empties the changes list keeps it, and still names the changes the page saw', rs);
    const p2 = await t.prepare();
    Object.assign(sl, {changes:[{kind:'cash', from:12500, to:20000}], editedAt:1795500060}); t.st.job = {...t.st.job, id:3}; await t.poll(); await settle();
    await t.act('editAgain'); await settle(); await t.act('ostSaveOpen');   // a new job sends the page to Upload: back to the edit page
    const after = pwHere(t);
    check(back.page && t.Q('.pickers') && t.Q('.ost-save') && p2.body?.changes?.some(c=>c.idx === 303 && c.inv === 1) && !after.page && !after.review && !after.box, 'Prepared-changes warning: the next successful Prepare ends it (shown before, gone after)', after); }
  // the page opens while the engine already holds save A prepared (an engine restart: changes []); Restore original ends it.
  // A save without a saved-at stamp, so neither editedAt nor the changes list tells Restore apart: modified false does.
  { const t = await real({setup:(st, A) => { unprepB(st); Object.assign(st.slots.find(s=>s.file === A), {modified:true, changes:[], editedAt:null}); st.readyToUpload = true;
      st.job = {...st.job, id:4, kind:'patch', status:'done', stage:'ready_to_upload'}; }});
    const up = !!t.Q('[data-action="editAgain"]'); await t.act('editAgain'); await settle(); await t.open(); await t.act('ostSaveOpen');
    const w = pwHere(t);
    check(up && w.page.includes(EN.pwHead) && w.page.includes(pwBody) && w.review.includes(EN.pwHead) && w.box.includes(EN.pwHead) && t.Q('.ost-save .ost-picks-warn'),
      'Prepared-changes warning: a page that opens while the engine already holds the save prepared (restart, reload) says so on the edit page, in Review and in the save box', w);
    const sl = t.st.slots.find(s=>s.file === t.A); Object.assign(sl, {modified:false, changes:[]}); delete sl.editedAt; t.st.readyToUpload = false;
    t.st.job = {...t.st.job, id:5, kind:'restore', status:'done', stage:'ready_to_upload'}; await t.poll(); await settle();
    const r = pwHere(t);
    check(w.page && t.Q('.pickers') && !r.page && !r.review && !r.box, 'Prepared-changes warning: Restore original ends it (shown before, gone after)', r); }
  // a Save Swap stays at the next Prepare (the engine starts from the save swapped in): alone it is no reason to warn, also
  // after an engine restart that emptied the list; with other changes, only those are named
  for (const [what, changes, warns] of [['a Save Swap alone', [{kind:'swap', from:0, to:1}], ''], ['a Save Swap, after an engine restart', [], ''], ['a Save Swap and a bank amount', [{kind:'swap', from:0, to:1}, {kind:'bank', from:5000, to:999999999}], tvx(EN.pwHeadList, {list:EN.bank})]]) {
    const t = await real({setup:(st, A) => { unprepB(st); Object.assign(st.slots.find(s=>s.file === A), {modified:true, changes, editedAt:1795500000, swappedFrom:{user:'Friend_99', subtitle:'Back to the Coast'}}); st.readyToUpload = true;
      st.job = {...st.job, id:8, kind:'patch', status:'done', stage:'ready_to_upload'}; }});
    await t.act('editAgain'); await settle(); const w = pwHere(t);
    check(t.Q('.pickers') && (warns ? w.page.includes(warns) && w.review.includes(warns) : !w.page && !w.review), `Prepared-changes warning: ${what}: ${warns ? 'names the bank amount only' : 'no warning'}`, w); }
  // the next successful Prepare with the same changes list ends it: on a stamped save by its new editedAt alone (the job
  // record left as it was), on a save without a saved-at stamp (editedAt missing every time) by the engine's new done job
  for (const stamp of [true, false]) {
    const t = await real({setup:(st, A) => { unprepB(st); Object.assign(st.slots.find(s=>s.file === A), {modified:true, changes:[{kind:'bank', from:5000, to:999999999}], editedAt:stamp ? 1795500000 : null}); st.readyToUpload = true;
      st.job = {...st.job, id:6, kind:'patch', status:'done', stage:'ready_to_upload'}; }});
    await t.act('editAgain'); await settle();
    const w = pwHere(t);
    await t.act('rowMax', {'data-key':BANK}); const p = await t.prepare();
    if (stamp) t.st.slots.find(s=>s.file === t.A).editedAt = 1795500060; else t.st.job = {...t.st.job, id:7};
    await t.poll(); await settle(); await t.act('editAgain'); await settle();
    const r = pwHere(t);
    check(w.page.includes(tvx(EN.pwHeadList, {list:EN.bank})) && p.body && t.Q('.pickers') && !r.page && !r.review,
      `Prepared-changes warning: ${stamp ? 'a stamped save: the new editedAt' : 'a save without a saved-at stamp: the new done Prepare job'} ends it (same changes list; shown before, gone after)`, [w, r]); }
  // G (real-data-2): the 3D stage's 'ready' event lists its stand-in pieces (similar); the studio names them beside the
  // missing-pieces note, and a card whose picture is drawn from a stand-in 3D model gets a small 'similar model' mark
  { const storage = new Map([['astra.stage3d.on', '1']]), g = createHarness(true, storage), sb = g.sandbox, SIM = new Set(), simItems = [];
    new vm.Script(fs.readFileSync(path.join(here,'stage3d.locales.js'),'utf8'),{filename:'stage3d.locales.js'}).runInContext(sb); withStudio(g);
    g.doc.createElement = tag=>new Element(tag, {}, g.doc);
    sb.IntersectionObserver = class { constructor(fn) { this.fn = fn; } observe(el) { this.fn([{isIntersecting:true, target:el}]); } unobserve() {} disconnect() {} };
    sb.Stage3D = {choice:()=>true, enabled:()=>true, setEnabled:()=>{}, words:()=>sb.STAGE3D_COPY.en, thumbCancel:()=>{}, thumbClose:()=>{},
      thumb:(who, id)=>Promise.resolve('blob:review-' + id), thumbImg:(url, cls)=>`<span class="s3d-thumb ${cls}" data-u="${url}"></span>`, isSimilar:(who, id)=>who === 'lucia' && SIM.has(id),
      create() { const subs = {}; return {on(n, fn) { (subs[n] ||= []).push(fn); return this; }, mount() { return this; }, dispose() {},
        setLook(who, pieces) { setImmediate(()=>(subs.ready || []).forEach(fn=>fn({ok:true, who, shown:pieces.map(p=>p.item), missing:[], similar:pieces.map(p=>p.item).filter(i=>simItems.includes(i))}))); return Promise.resolve({ok:true}); }}; }};
    const D0 = sb.SaveDemoOutfitStudio(0), worn = D0.looks.find(l=>l.kind === 'worn'), cargo = D0.models.flatMap(m=>m.v).find(x=>x.id === worn.kits[1][0]);
    simItems.push(cargo.item3d || cargo.id);
    g.scenario('edit'); g.click('[data-action="edCat"][data-cat="clothing"]'); await flush();
    g.click('[data-action="ostOpen"]'); await settle();
    g.click('[data-action="ostTab"][data-tab="top"]'); await settle();
    const its = c => String(c?.querySelector('.ost-card-3d')?.attrs['data-u'] || '').replace('blob:review-', '');
    const first = its(g.root.querySelectorAll('.ost-card').find(c=>c.querySelector('.ost-card-3d')));   // a card picture drawn from a 3D model
    SIM.add(first); g.click('[data-action="ostTab"][data-tab="top"]'); await settle();   // that model is a stand-in; a redraw
    const W = sb.STAGE3D_COPY.en, simW = W.similar.charAt(0).toUpperCase() + W.similar.slice(1), note = deep(g.root.querySelector('#ost-3d-miss'));
    check(note.includes(simW + ': ') && note.includes(cargo.name) && !note.includes(W.missingList.split('{list}')[0]), 'Outfit studio (review): the 3D stage\'s stand-in pieces (ready: similar) are named beside the stage ("Similar model: <piece>")');
    const cards = g.root.querySelectorAll('.ost-card'), drawn = cards.filter(c=>c.querySelector('.ost-card-3d'));
    const marked = cards.filter(c=>c.querySelector('.ost-card-sim'));
    check(first && drawn.length > 1 && marked.length >= 1 && marked.length < drawn.length && drawn.every(c=>!!c.querySelector('.ost-card-sim') === (its(c) === first)) && marked.every(c=>deep(c.querySelector('.ost-card-sim')).includes(W.similar)),
      'Outfit studio (review): a card whose picture is drawn from a stand-in 3D model has a small "similar model" mark; the other cards have none');
    // 2026-12-11 repair: isSimilar undefined (not known yet) is no mark; only true is
    sb.Stage3D.isSimilar = (who, id)=>id === first ? true : undefined; g.click('[data-action="ostTab"][data-tab="top"]'); await settle();
    const cards2 = g.root.querySelectorAll('.ost-card'), drawn2 = cards2.filter(c=>c.querySelector('.ost-card-3d'));
    check(drawn2.length > 1 && drawn2.every(c=>!!c.querySelector('.ost-card-sim') === (its(c) === first)),
      'Outfit studio (review): a card whose 3D model is not known yet as exact or stand-in (isSimilar undefined) has no "similar model" mark', drawn2.length); }
  // H (test-honesty-1): while the page is busy (here: the network is down) the studio changes nothing: Wear it now is off,
  // and an ostPut or ostWear that comes anyway does nothing
  { const t = await real({studio:withLook([P1, P2], [model(P1), model(P2)])});
    await t.open(); await t.tryOn('nRv');
    const D0 = t.S.data[0].d, extra = D0.models.find(m=>m.slot !== P1.slot && m.slot !== P2.slot && m.v.some(v=>!v.why && !v.owned)), ev = extra.v.find(v=>!v.why && !v.owned);
    const look0 = t.S.look[0].map(x=>x.id).join(), msg0 = t.msg(), wearOn = t.Q('[data-action="ostWear"]') && !t.Q('[data-action="ostWear"]').disabled;
    t.st.network = {...(t.st.network || {}), ok:false}; await t.poll(); await settle();
    const wearOff = !!t.Q('[data-action="ostWear"]')?.disabled;
    await t.act('ostPut', {'data-key':extra.key, 'data-id':ev.id}); await t.act('ostWear'); await settle();
    const look1 = t.S.look[0].map(x=>x.id).join(), msg1 = t.msg();
    t.st.network = {...t.st.network, ok:true}; await t.poll(); await settle();
    const p = await t.prepare();
    check(wearOn && wearOff, 'Outfit studio (review): Wear it now is off while the page is busy (no network), on again before');
    check(look1 === look0 && msg1 === msg0 && !p.pick.length && !p.pieces.length, 'Outfit studio (review): while the page is busy, a piece click (ostPut) and Wear it now (ostWear) change nothing: same look, no message, nothing in the changes'); }
  console.log('PASS: Outfit studio review of 0.8.9: Wear it now never picks an unowned story piece or hideout watch (tags, message, button); hideout watches tagged and refused in Save as preset.');
}
// 2026-12-11 Share codes (Trial, ui/share.js): Save Garage's SG1 outfit and SGV1 car codes. Paste a code (POST
// /api/share_read), Ready builds (POST /api/share_picks, pictures pic/share/<stem>.webp), Make a code (POST
// /api/share_outfit_code, /api/share_car_code). A car goes into the phone list basket like a saved car look; an outfit goes
// into the Outfit editor's basket only after the Outfit editor's own check. All engine and pasted text shows as text.
async function shareCodesChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const settle = async () => { for (let i = 0; i < 6; i++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const LANGS = ['en','zh','zh-TW','ja','ko','es','pt-BR','de','fr','ru'];
  const withShare = (h, studio = false) => { for (const f of [...(studio ? ['outfit-stage.js','outfit-studio.js'] : []), 'share.js']) new vm.Script(fs.readFileSync(path.join(here,f),'utf8'),{filename:f}).runInContext(h.sandbox); return h; };
  const MASCOT = 'SG1-J-y-YvfAAAAUTiHJAIYyTHNgCFgLnWADfRQgcAhFn2yABeR4w8AOzUlnkA-NNhRADpf-X2APOjn7I';   // engine rims/outfits.json, Blue Fur Mascot
  const HOSTILE = '<img src=x onerror=alert(1)>"\'';
  // ---- files: loaded before app.js, no network, no timers, no pictures of its own, no inline handlers
  { const html = fs.readFileSync(path.join(here,'index.html'),'utf8'), css = fs.readFileSync(path.join(here,'share.css'),'utf8'), js = fs.readFileSync(path.join(here,'share.js'),'utf8');
    check(/<link rel="stylesheet" href="share\.css">/.test(html) && /<script defer src="share\.js"><\/script>/.test(html) && html.indexOf('share.js') < html.indexOf('src="app.js"'),'Share codes: index.html loads share.css and share.js (before app.js)');
    check(!/http|url\(|@import/i.test(css),'Share codes: share.css has no web address, url( or @import');
    check(!/setTimeout|setInterval|fetch\(|XMLHttpRequest|<img|<image |https?:|\son[a-z]+=|innerHTML|localStorage|eval\(|new Function/.test(js),'Share codes: share.js has no timer, no network, no picture of its own, no inline handler, no storage');
    check((fs.readFileSync(path.join(here,'app.js'),'utf8').match(/<image href=/g) || []).length === 3,'Share codes: picBox stays the only place that draws a picture (3 <image href= in app.js)');
    const copy = createHarness().sandbox.UI_COPY, EN = copy.en;
    const used = [...new Set([...js.matchAll(/\bt[v]?\('(shc[A-Za-z_]+)'/g)].map(m=>m[1]).filter(k=>!k.endsWith('_')))];
    const all = Object.keys(EN).filter(k=>k.startsWith('shc')), fam = all.filter(k=>/^shc(Err|CarWhy|Why)_/.test(k));
    const same = new Set(['de:shcOutfit','de:shcOutfits']);   // "Outfit" is the German word too
    const marks = s => (String(s).match(/\{\w+\}/g) || []).sort().join();
    const miss = used.filter(k=>!EN[k]), bad = LANGS.flatMap(l=>all.filter(k=>typeof copy[l][k] !== 'string' || !copy[l][k] || marks(copy[l][k]) !== marks(EN[k]) || (l !== 'en' && copy[l][k] === EN[k] && !same.has(l + ':' + k))).map(k=>l + ':' + k));
    check(used.length > 50 && fam.length >= 30 && !miss.length && !bad.length,'Share codes: every text it uses is there and translated in all 10 languages, with the same {marks}' + (miss.length || bad.length ? ' (' + [...miss, ...bad].slice(0, 6).join(', ') + ')' : ''));
    const errs = ['share_empty','share_too_long','share_not_code','share_outfit_code','share_version','share_checksum','share_bad_code','share_base_changed','share_unknown_model','bad_slot','bad_request','not_offered','share_empty_outfit','share_unsupported','garage_layout','stale_item','record_shared','share_no_record','model_held_back','share_edition_car'];
    check(errs.every(c=>EN['shcErr_' + c]),'Share codes: every refusal code of the share routes (docs/API.md) has its own short sentence');
    const whys = ['model_held_back','share_edition_car','share_tracker','look_refused','share_wrong_part','share_not_this_car','share_unknown_parts'], sgs = ['share_wrong_part','share_foreign_row','share_tracker'];
    check(whys.every(c=>EN['shcWhy_' + c]) && sgs.every(c=>EN['shcSg_' + c]) && EN.shcWhyOther.includes('{code}') && EN.shcSgOther.includes('{code}') && sgs.every(c=>EN['shcSg_' + c].includes('Save Garage')),'Share codes: every reason a car is not added (pickWhy) and every refusal of Save Garage\'s own import has its own sentence'); }

  // ---- the demo: the group entry in Vehicles and in Clothing
  const h = withShare(createHarness()), EN = h.sandbox.UI_COPY.en, Q = s=>h.root.querySelector(s), QA = s=>h.root.querySelectorAll(s);
  let copied = null; h.sandbox.navigator.clipboard = {writeText:async text=>{ copied = text; }};
  h.scenario('edit'); h.click('[data-action="edCat"][data-cat="vehicles"]'); await settle();
  const zone = () => h.doc.getElementById('shc-zone');
  check(zone() && deep(zone()).includes(EN.shcZoneTitle) && deep(zone()).includes(EN.shcName) && zone().querySelector('.trial-chip') && Q('[data-action="shcOpen"]') && QA('#shc-zone').length === 1,'Share codes: its own card in Vehicles, under New features · Trial, with a Trial chip and an Open button');
  h.click('[data-action="edCat"][data-cat="clothing"]'); await settle();
  check(zone() && QA('#shc-zone').length === 1 && h.doc.getElementById('ecat-pane-clothing').querySelector('#shc-zone'),'Share codes: the same card in Clothing & Outfits (one on the page: only the open pane has it)');
  h.click('[data-action="edCat"][data-cat="vehicles"]'); await settle();
  h.click('[data-action="shcOpen"]'); await settle();
  check(QA('.shc-tab').length === 3 && Q('#shc-text') && Q('[data-action="shcRead"]').disabled,'Share codes: opens on Paste a code, with three tabs; Read waits for text');
  const D = h.sandbox.SaveDemoShare, picks = D.picks().picks, SAN = picks[0].code, COM = picks[1].code;
  const paste = async (text, r = h) => { const box = r.root.querySelector('#shc-text'); box.value = text; r.dispatch('input', box); await flush(); r.click('[data-action="shcRead"]'); await settle(); };
  // a pasted vehicle code, inside a chat message
  await paste('yo check my bike ' + SAN + ' :)');
  { const card = Q('.shc-car'), t = deep(card);
    check(card && t.includes('Sanchez') && t.includes(EN.shcParts.replace('{n}', '122')) && card.querySelector('.trial') && t.includes(EN.shcLostRows.replace('{n}', '6')) && t.includes(EN.shcLostPlateAny) && !t.includes(EN.shcLostPlate.split('{plate}')[0]) && !t.includes('—') && Q('[data-action="shcAddCar"][data-key="paste"]'),'Share codes: a pasted car code (in a chat message) shows the car, its parts, the Trial tag, what is not carried over (its 6 extra items and its fixed plate, which has no text to show) and Add');
    check(card && !card.querySelector('.shc-sg'),'Share codes: a car code Save Garage itself takes (the Sanchez) has no Save Garage line');
    h.click('[data-action="shcAddCar"][data-key="paste"]'); await settle();
    check(deep(Q('.shc-car')).includes(EN.shcCarWhy_notListed),'Share codes (demo): a car that is not in this save\'s phone list says so in words (the demo list has no Sanchez)'); }
  await paste(COM);
  { const t = deep(Q('.shc-car'));
    check(t.includes('Comet') && t.includes(EN.shcLostPlate.replace('{plate}', '447  07G')) && t.includes(EN.shcLostRows.replace('{n}', '3')),'Share codes: the N.O.O.S.E Comet code says its own plate is not carried over'); }
  // 2026-12-11: Save Garage's own import refuses the Comet's code (four parts of another car). The card says so above its
  // Add button, in words, and the car can still be added
  { const card = Q('.shc-car'), sg = card.querySelector('.shc-sg'), cls = card.children.map(c=>c.attrs.class || '');
    check(sg && deep(sg).includes(EN.shcSg_share_wrong_part) && !deep(sg).includes('share_wrong_part') && card.querySelectorAll('.shc-sg').length === 1 && Q('[data-action="shcAddCar"][data-key="paste"]') && !Q('[data-action="shcAddCar"][data-key="paste"]').disabled
      && cls.findIndex(c=>/\bshc-sg\b/.test(c)) > -1 && cls.findIndex(c=>/\bshc-sg\b/.test(c)) < cls.findIndex(c=>/\bshc-acts\b/.test(c)),'Share codes: a code Save Garage itself refuses (the Comet: parts of another car) says so above the Add button, in words, and can still be added'); }
  // bad codes: one short sentence each, with the engine's code under it
  for (const [text, code] of [['hello there', 'share_not_code'], ['SGV2-abcdef', 'share_version'], [SAN.slice(0, -3) + 'xyz', 'share_checksum']]) {
    await paste(text);
    check(Q('.shc-err') && deep(Q('.shc-err')).includes(EN['shcErr_' + code]) && deep(Q('.shc-code-id')).includes(code) && !Q('.shc-car') && !Q('.shc-outfit'),`Share codes: a bad code (${code}) shows a short sentence, not a card`);
  }
  // a pasted outfit code: Jason's Blue Fur Mascot, 3 of its pieces in no list; the Outfit editor refuses it, in words
  await paste(MASCOT);
  { const card = Q('.shc-outfit'), t = deep(card);
    check(card && t.includes(EN.shcOutfitOf.replace('{who}', 'Jason')) && t.includes(EN.shcPieces.replace('{n}', '8')) && card.querySelectorAll('.shc-piece').filter(e=>/\bunknown\b/.test(e.attrs.class || '')).length === 3 && t.includes('Novelty gloves (Mascot costume)') && t.includes(EN.shcUnknown.replace('{n}', '3')) && card.querySelector('.trial'),'Share codes: a pasted outfit code shows whose outfit, its 8 pieces by name, the 3 in no list and the Trial tag');
    h.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
    const m = deep(Q('.shc-outfit .shc-msg'));
    check(m.includes(EN.shcOeNo.split('{why}')[0].trim()) && m.includes('5e478c3c') && m.includes('in no garment list'),'Share codes: the Outfit editor\'s refusal is shown as text (the piece it refuses)'); }
  // Ready builds: pictures through picBox, notes, Trial tags, Copy code
  h.click('[data-action="shcTab"][data-tab="ready"]'); await settle();
  { const cards = QA('.shc-pick'), imgs = QA('.shc-pick image').map(i=>i.attrs.href || '');
    check(cards.length === 2 && deep(cards[0]).includes('Energy Drink Sanchez') && deep(cards[1]).includes('N.O.O.S.E Comet') && cards.every(c=>c.querySelectorAll('.trial').length === 1 && c.querySelector('.shc-pick-t').querySelector('.trial') && c.querySelector('.shc-note')),'Share codes: Ready builds shows the two builds with their notes and one Trial tag each, in the head');
    check(!cards[0].querySelector('.shc-sg') && cards[1].querySelectorAll('.shc-sg').length === 1 && deep(cards[1].querySelector('.shc-sg')).includes(EN.shcSg_share_wrong_part) && cards[1].querySelector('[data-action="shcAddCar"]'),'Share codes: the ready N.O.O.S.E Comet says that Save Garage itself refuses its code, and keeps its Add button; the Sanchez has no such line');
    check(imgs.length === 2 && /^pic\/share\/energy_drink_sanchez\.webp\?v=[0-9a-f]{8}$/.test(imgs[0]) && /^pic\/share\/noose_comet\.webp\?v=[0-9a-f]{8}$/.test(imgs[1]),'Share codes: the build pictures load from pic/share/<stem>.webp through picBox');
    h.click('[data-action="shcCopyPick"][data-i="1"]'); await settle();
    check(copied === COM && deep(h.doc.getElementById('toasts')).includes(EN.shcCopied),'Share codes: Copy code puts the build\'s code on the clipboard and says so');
    check(Q('[data-action="shcAddCar"][data-key="pick:0"]'),'Share codes: a ready build has the same Add button as a pasted car'); }
  // Make a code: Lucia's saved outfit and the car with a record key
  h.click('[data-action="shcTab"][data-tab="make"]'); await settle();
  { const o = Q('[data-action="shcMakeOutfit"][data-who="0"]'), c = QA('[data-action="shcMakeCar"]');
    check(o && o.attrs['data-slot'] === '880274e1' && c.length === 1 && c[0].attrs['data-k'] === '0000a1b2' && deep(Q('.shc-make')).includes('Progen Emerus'),'Share codes: Make a code lists Lucia\'s saved outfit and the cars that can be shared');
    copied = null; h.dispatch('click', o); await settle();
    const box = Q('#shc-code-o0880274e1');
    check(box && /^SG1-L-/.test(box.textContent) && copied === box.textContent && box.attrs.readonly !== undefined,'Share codes: Copy code on an outfit makes the code, shows it in a read-only box and copies it');
    const made = copied;
    h.dispatch('click', Q('[data-action="shcMakeCar"]')); await settle();
    check(/^SGV1-/.test(copied) && Q('#shc-code-c0000a1b2'),'Share codes: Copy code on a car makes its code and copies it');
    h.click('[data-action="shcWho"][data-who="1"]'); await settle();
    check(deep(Q('.shc-make')).includes(EN.shcNoOutfits.replace('{who}', 'Jason')),'Share codes: Jason with no saved outfit says so');
    // the code made here reads back, and passes the Outfit editor check into a free outfit place
    h.click('[data-action="shcTab"][data-tab="paste"]'); await settle();
    await paste(made);
    check(Q('.shc-outfit') && deep(Q('.shc-outfit')).includes(EN.shcOutfitOf.replace('{who}', 'Lucia')),'Share codes: a code made here reads back as Lucia\'s outfit');
    h.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
    check(deep(Q('.shc-outfit .shc-msg')).includes(EN.shcOeAdded.split('{who}')[0]),'Share codes: a clean check puts the outfit into the Outfit editor\'s changes');
    h.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
    check(deep(Q('.shc-outfit .shc-msg')).includes(EN.shcOeSame),'Share codes: the same outfit twice is not added twice'); }
  { const ids = QA('[id]').map(e=>e.id).filter(Boolean);
    check(new Set(ids).size === ids.length,'Share codes: every id on the page is unique');
    check(!h.fetches.length,'Share codes (demo): no request leaves the page'); }
  for (const l of LANGS) { h.language(l); await settle();
    const t = deep(zone());
    check(zone() && t.includes(h.sandbox.UI_COPY[l].shcName) && !t.includes('undefined') && !t.includes('NaN') && !/\{(who|n|name|button|code|plate|why|id)\}/.test(t),`Share codes in ${l}: its texts, no "undefined", no {placeholder} left`); }
  h.language('en'); await settle();
  // the Blue Fur Mascot in Jason's own outfit list: Trial tag and the engine's note
  { h.scenario('outfit_presets'); await settle();
    h.click('[data-action="presetWho"][data-who="1"]'); await settle();
    const tile = QA('.preset-pick').find(x=>deep(x).includes('Blue Fur Mascot'));
    check(tile && tile.querySelector('.trial') && deep(tile.querySelector('.preset-note')).includes('three of its eight pieces are in no garment list'),'Share codes: an own outfit from a share code (ownTrial) shows its Trial tag and its note'); }
  check(/Share codes \(Trial\)/.test(fs.readFileSync(path.join(here,'app.js'),'utf8')) && /share code formats are Save Garage/.test(fs.readFileSync(path.join(here,'app.js'),'utf8')),'Share codes: About & credits says the code formats are Save Garage\'s');

  // ---- real transport: the routes, the phone pick, the Outfit editor path, hostile text
  { const D0 = createHarness().sandbox, st = D0.SaveDemo.create('edit').state, sent = [];
    const veh = JSON.parse(JSON.stringify(D0.SaveDemo.catalog('vehicles',0,'vehicles',st.policy)));
    veh.items.push({...JSON.parse(JSON.stringify(veh.items.find(i=>i.id === 'akane'))), id:'sanchez', name:'Maibatsu Sanchez', maker:'Maibatsu', cls:'motorcycle', pic:'sanchez'});
    const reads = {[SAN]:picks[0].read, [COM]:picks[1].read};
    let mascotRead = null, checkMode = 'refuse', carErr = 'record_shared';
    const evil = {kind:'vehicle', trial:true, code:'SGV1-evil', id:'akane', name:HOSTILE, game:HOSTILE, class:HOSTILE, n:3, parts:'0'.repeat(24), pick:null, pickWhy:HOSTILE, plate:HOSTILE, notCarried:{rows:1, plate:true, name:true, preset:true}};
    const r = withShare(createHarness(false)); await flush();
    let clip = null; r.sandbox.navigator.clipboard = {writeText:async text=>{ clip = text; }};
    const ok = x => ({ok:true, json:async()=>JSON.parse(JSON.stringify(x))}), no = (error, detail = '') => ({ok:false, status:409, json:async()=>({error, detail})});
    r.sandbox.fetch = async(url, options = {})=>{
      if (options.method !== 'POST') return ok(st);
      const body = JSON.parse(options.body || '{}'); sent.push({url, body});
      if (url === '/api/catalog') return ok(body.kind === 'vehicles' ? veh : D0.SaveDemo.catalog(body.kind, body.inv, 'edit', st.policy));
      if (url === '/api/share_read') { const t = body.text;
        if (t.includes('EVILOUTFIT')) { const m = mascotRead ||= D0.SaveDemoShare.read(MASCOT);
          return ok({...m, labelName:HOSTILE, kits:[{...m.kits[0], known:true, name:HOSTILE}, {...m.kits[1], known:false, name:'', item:HOSTILE}, ...m.kits.slice(2)]}); }
        if (t.includes('EVIL')) return ok(evil);
        if (t.includes('ERRCODE')) return no(HOSTILE);
        if (t.includes(MASCOT)) return ok(mascotRead ||= D0.SaveDemoShare.read(MASCOT));
        const hit = Object.keys(reads).find(c=>t.includes(c)); return hit ? ok(reads[hit]) : no('share_not_code'); }
      if (url === '/api/share_picks') return ok({picks:[...D0.SaveDemoShare.picks().picks, {id:'x', kind:'vehicle', name:HOSTILE, note:HOSTILE, trial:true, pic:'../x"', code:'SGV1-' + HOSTILE, read:null, problem:HOSTILE}]});
      if (url === '/api/outfit_editor') { const oe = JSON.parse(JSON.stringify(D0.SaveDemo.outfitEditor())); oe.characters[0].slots.find(x=>x.slot === '880274e1').labelName = HOSTILE; return ok(oe); }
      if (url === '/api/outfit_editor_check') { const who = Object.keys(body.edit)[0], slot = Object.keys(body.edit[who].slots)[0];
        return checkMode === 'refuse' ? no('outfit_refused', `Outfit editor (outfit ${who}:${slot}): Piece 8580b9d6 is not owned. ${HOSTILE}`) : ok({problems:{[who]:{[slot]:checkMode === 'probs' ? ['unknown_state'] : []}}}); }
      if (url === '/api/share_outfit_code') return ok({code:'SG1-L-' + HOSTILE, who:body.who, slot:body.outfit, trial:true});
      if (url === '/api/share_car_code') return no(carErr);
      if (url === '/api/patch') return ok({job:'job1'});
      return ok({});
    };
    await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="vehicles"]'); await settle();
    const RQ = s=>r.root.querySelector(s);
    r.click('[data-action="shcOpen"]'); await settle();
    await paste('look: ' + SAN, r);
    const rd = sent.filter(x=>x.url === '/api/share_read');
    check(rd.length === 1 && rd[0].body.text === 'look: ' + SAN && Object.keys(rd[0].body).join() === 'text','Share codes (real transport): Read posts /api/share_read {text} with the whole pasted text');
    r.click('[data-action="shcAddCar"][data-key="paste"]'); await settle();
    check(deep(RQ('.shc-car .shc-msg')).includes(EN.shcCarAdded.replace('{name}', 'Sanchez').split('{button}')[0]),'Share codes: Add puts the car into the phone list changes and says so');
    r.click('[data-action="shcAddCar"][data-key="paste"]'); await settle();
    check(deep(RQ('.shc-car .shc-msg')).includes(EN.shcCarWhy_already),'Share codes: Add twice says it is already in your changes');
    // the outfit: refused (names the piece), then problems in words, then clean -> the Outfit editor's own basket
    await paste(MASCOT, r);
    r.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
    { const ck = sent.filter(x=>x.url === '/api/outfit_editor_check').at(-1), m = deep(RQ('.shc-outfit .shc-msg'));
      check(ck && ck.body.slot === 'sdimg_SAVEDATASARC0001' && JSON.stringify(Object.keys(ck.body.edit)) === '["jason"]' && Object.keys(ck.body.edit.jason.slots).length === 1,'Share codes: Add outfit posts /api/outfit_editor_check {slot, edit: {jason: {slots: {<free place>: …}}}}');
      check(m.includes('Jason look setting (in most mission looks) (8580b9d6)') && m.includes(HOSTILE) && !r.root.querySelector('img'),'Share codes: an Outfit editor refusal names the piece and shows any markup in it as text'); }
    checkMode = 'probs'; r.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
    check(deep(RQ('.shc-outfit .shc-msg')).includes('unknown state'),'Share codes: problems from the check are said in words, nothing added');
    checkMode = 'pass'; r.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
    const ck = sent.filter(x=>x.url === '/api/outfit_editor_check').at(-1), place = Object.keys(ck.body.edit.jason.slots)[0], target = mascotRead.target;
    check(JSON.stringify(ck.body.edit.jason.slots[place]) === JSON.stringify({kits:target.kits, label:target.label}),'Share codes: the check gets the code\'s pieces with their states and its name, as an Outfit editor edit');
    r.click('[data-action="patch"]'); await settle();
    { const pb = sent.filter(x=>x.url === '/api/patch').at(-1), ph = pb && pb.body.changes.find(c=>c.src === 'phone');
      check(ph && JSON.stringify(ph.pick) === JSON.stringify([picks[0].read.pick]) && /^sanchez\|x=[0-9a-f]+$/.test(ph.pick[0]),'Share codes: Prepare sends the car as the phone change\'s pick "<id>|x=<parts>", like a saved car look');
      check(pb && JSON.stringify(pb.body.outfitEditor) === JSON.stringify({jason:{slots:{[place]:{kits:target.kits, label:target.label}}}}),'Share codes: Prepare sends the outfit as outfitEditor, the Outfit editor\'s own path (no new save writing)'); }
    // hostile text: names, notes, why, plate, error codes, made codes
    r.click('[data-action="shcClearText"]'); await settle();
    await paste('EVIL', r);
    { const t = deep(RQ('.shc-car'));
      check(t.includes(HOSTILE) && !r.root.querySelector('img') && r.root.innerHTML.includes('&lt;img src=x onerror=alert(1)&gt;&quot;&#39;') && !RQ('[data-action="shcAddCar"][data-key="paste"]'),'Share codes: a hostile name, plate and why from the engine show as text; no pick, no Add'); }
    await paste('EVILOUTFIT', r);
    { const card = RQ('.shc-outfit'), ps = card ? card.querySelectorAll('.shc-piece').map(deep) : [];
      check(card && deep(card.querySelector('.shc-res-t b')).trim() === HOSTILE && ps.some(x=>x.trim() === HOSTILE) && ps.some(x=>x.includes(EN.shcPieceUnknown.replace('{id}', HOSTILE))) && !r.root.querySelector('img'),'Share codes: a hostile outfit name, piece name and piece id from the engine show as text'); }
    await paste('ERRCODE', r);
    check(deep(RQ('.shc-err')).includes(HOSTILE) && !r.root.querySelector('img'),'Share codes: a hostile error code shows as text');
    r.click('[data-action="shcTab"][data-tab="ready"]'); await settle();
    { const cards = r.root.querySelectorAll('.shc-pick'), imgs = r.root.querySelectorAll('.shc-pick image').map(i=>i.attrs.href || '');
      check(cards.length === 3 && deep(cards[2]).includes(HOSTILE) && !r.root.querySelector('img') && imgs.length === 2 && sent.filter(x=>x.url === '/api/share_picks').length === 1,'Share codes: a hostile ready build shows its name, note and problem as text, and its bad picture name draws no picture');
      r.click('[data-action="shcCopyPick"][data-i="2"]'); await settle();
      check(clip === 'SGV1-' + HOSTILE,'Share codes: Copy code copies the code exactly as given'); }
    r.click('[data-action="shcTab"][data-tab="make"]'); await settle();
    check(deep(RQ('.shc-make')).includes(EN.shcPlace.replace('{n}', '1') + ' · ' + HOSTILE) && !r.root.querySelector('img'),'Share codes: a hostile saved-outfit name in Make a code shows as text');
    { r.dispatch('click', RQ('[data-action="shcMakeOutfit"][data-who="0"]')); await settle();
      const oc = sent.filter(x=>x.url === '/api/share_outfit_code').at(-1), box = RQ('#shc-code-o0880274e1');
      check(oc && JSON.stringify(oc.body) === JSON.stringify({slot:'sdimg_SAVEDATASARC0001', who:'lucia', outfit:'880274e1'}),'Share codes: Copy code posts /api/share_outfit_code {slot, who, outfit}');
      check(box && box.textContent === 'SG1-L-' + HOSTILE && clip === 'SG1-L-' + HOSTILE && !r.root.querySelector('img'),'Share codes: a made code shows as text in its box and is copied');
      r.dispatch('click', RQ('[data-action="shcMakeCar"]')); await settle();
      const cc = sent.filter(x=>x.url === '/api/share_car_code').at(-1);
      check(cc && JSON.stringify(cc.body) === JSON.stringify({slot:'sdimg_SAVEDATASARC0001', key:'0000a1b2'}) && deep(RQ('.shc-make')).includes(EN.shcErr_record_shared),'Share codes: Copy code on a car posts /api/share_car_code {slot, key}; a refusal is one short sentence');
      carErr = HOSTILE; r.dispatch('click', RQ('[data-action="shcMakeCar"]')); await settle();
      check(deep(RQ('.shc-make')).includes(HOSTILE) && !r.root.querySelector('img'),'Share codes: an unknown refusal code shows as text'); }
    check(!sent.some(x=>!x.url.startsWith('/api/')),'Share codes: only engine routes are asked'); }

  // ---- real transport: Jason's only empty outfit place is the one he wears: no free place, nothing checked
  { const D0 = createHarness().sandbox, st = D0.SaveDemo.create('edit').state, sent = [];
    const oe = JSON.parse(JSON.stringify(D0.SaveDemo.outfitEditor())), J = oe.characters[1], kit = [J.pieces[0]];
    J.slots.forEach((x, i)=>{ if (i) Object.assign(x, {empty:false, label:'cbe62f7c', labelName:'Outfit', kits:kit}); });
    J.current.slot = J.slots[0].slot;
    const r = withShare(createHarness(false)); await flush();
    const ok = x => ({ok:true, json:async()=>JSON.parse(JSON.stringify(x))});
    r.sandbox.fetch = async(url, options = {})=>{
      if (options.method !== 'POST') return ok(st);
      const body = JSON.parse(options.body || '{}'); sent.push({url, body});
      if (url === '/api/catalog') return ok(D0.SaveDemo.catalog(body.kind, body.inv, 'edit', st.policy));
      if (url === '/api/share_read') return ok(D0.SaveDemoShare.read(MASCOT));
      if (url === '/api/outfit_editor') return ok(oe);
      if (url === '/api/outfit_editor_check') { const who = Object.keys(body.edit)[0], slot = Object.keys(body.edit[who].slots)[0]; return ok({problems:{[who]:{[slot]:[]}}}); }
      return ok({});
    };
    await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="clothing"]'); await settle();
    r.click('[data-action="shcOpen"]'); await settle();
    await paste(MASCOT, r);
    r.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
    check(deep(r.root.querySelector('.shc-outfit .shc-msg')).includes(EN.shcOeFull.replace('{who}', 'Jason')) && !sent.some(x=>x.url === '/api/outfit_editor_check'),'Share codes: the outfit place Jason wears is never used, even when it is the only empty one (no free place, nothing checked)'); }
  // ---- real transport: an own outfit from a share code (ownTrial) with a hostile note: the note shows as text
  { const D0 = createHarness().sandbox, st = D0.SaveDemo.create('outfit_presets').state;
    const r = withShare(createHarness(false)); await flush();
    const ok = x => ({ok:true, json:async()=>JSON.parse(JSON.stringify(x))});
    r.sandbox.fetch = async(url, options = {})=>{
      if (options.method !== 'POST') return ok(st);
      const body = JSON.parse(options.body || '{}');
      if (url === '/api/catalog') { const c = JSON.parse(JSON.stringify(D0.SaveDemo.catalog(body.kind, body.inv, 'outfit_presets', st.policy)));
        for (const i of c.items || []) if (i.ownTrial) i.note = HOSTILE;
        return ok(c); }
      return ok({});
    };
    await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="clothing"]'); await settle();
    r.click('[data-action="presetWho"][data-who="1"]'); await settle();
    r.click('[data-action="presetTab"][data-tab="normal"]'); await settle();
    const tile = r.root.querySelectorAll('.preset-pick').find(x=>deep(x).includes('Blue Fur Mascot'));
    check(tile && deep(tile.querySelector('.preset-note')).trim() === HOSTILE && !r.root.querySelector('img'),'Share codes: a hostile note on an own outfit from a share code shows as text'); }

  // ---- real transport: another save picked while the Outfit editor check is still out. The free place was found in the
  // first save; in the other save it may hold one of the user's outfits, so nothing goes into the other save's changes.
  { const D0 = createHarness().sandbox, st = D0.SaveDemo.create('edit').state, sent = [];
    const two = st.slots.filter(s=>/^sdimg_SAVEDATASARC\d{4}$/.test(s.file) && !s.locked).map(s=>s.file);
    const code = D0.SaveDemoShare.outfitCode({who:'lucia', outfit:'880274e1'}).code, outfit = D0.SaveDemoShare.read(code);
    let release = null; const gate = new Promise(res=>{ release = res; });
    const r = withShare(createHarness(false)); await flush();
    const ok = x => ({ok:true, json:async()=>JSON.parse(JSON.stringify(x))});
    r.sandbox.fetch = async(url, options = {})=>{
      if (options.method !== 'POST') return ok(st);
      const body = JSON.parse(options.body || '{}'); sent.push({url, body});
      if (url === '/api/catalog') return ok(D0.SaveDemo.catalog(body.kind, body.inv, body.kind === 'vehicles' ? 'vehicles' : 'edit', st.policy));
      if (url === '/api/share_read') return ok(outfit);
      if (url === '/api/outfit_editor') return ok(D0.SaveDemo.outfitEditor());
      if (url === '/api/outfit_editor_check') { await gate; const who = Object.keys(body.edit)[0], slot = Object.keys(body.edit[who].slots)[0]; return ok({problems:{[who]:{[slot]:[]}}}); }
      if (url === '/api/patch') return ok({job:'job1'});
      return ok({});
    };
    await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="clothing"]'); await settle();
    r.click('[data-action="shcOpen"]'); await settle();
    await paste(code, r);
    r.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
    const ck = sent.filter(x=>x.url === '/api/outfit_editor_check').at(-1);
    check(two.length >= 2 && ck && ck.body.slot === two[0],'Share codes (save switch): the demo has two saves and the check goes out for the first one');
    r.click('[data-action="ddToggle"][data-dd="save"]'); await settle();
    r.click(`[data-action="pickSlot"][data-value="${two[1]}"]`); await settle();
    release(); await settle();
    check(r.root.querySelector('[data-action="ddToggle"][data-dd="save"]').dataset.value === two[1] && r.sandbox.ShareCodes._state.msgs.get('paste')?.text === EN.shcWait,'Share codes (save switch): the other save is open and the late check answer says to press again, not that it was added');
    r.click('[data-action="patch"]'); await settle();
    const pb = sent.filter(x=>x.url === '/api/patch').at(-1);
    check(!pb || (pb.body.slot === two[1] && !pb.body.outfitEditor),'Share codes (save switch): the outfit checked for one save does not go into the other save\'s changes' + (pb ? ' (sent: ' + JSON.stringify(pb.body.outfitEditor || null).slice(0, 80) + ')' : '')); }

  // ---- real transport: the shared build in Car Studio and Review, Reset, own picks, untick, save switch, an own build kept
  { const D0 = createHarness().sandbox, sent = [];
    const SANR = picks[0].read, X = SANR.pick.split('|x=')[1], NPARTS = X.length / 8, SHARED = `Shared build (${NPARTS} parts)`;
    // mod(veh) changes the vehicle catalog of that harness: a full phone list, an owned Sanchez
    const carHarness = async (mod = ()=>{}) => {
      const st = D0.SaveDemo.create('edit').state, veh = JSON.parse(JSON.stringify(D0.SaveDemo.catalog('vehicles',0,'vehicles',st.policy)));
      veh.items.push({...JSON.parse(JSON.stringify(veh.items.find(i=>i.id === 'akane'))), id:'sanchez', name:'Maibatsu Sanchez', maker:'Maibatsu', cls:'motorcycle', pic:'sanchez'});
      mod(veh);
      const r = withShare(createHarness(false)); await flush();
      const ok = x => ({ok:true, json:async()=>JSON.parse(JSON.stringify(x))});
      r.sandbox.fetch = async(url, options = {})=>{
        if (options.method !== 'POST') return ok(st);
        const body = JSON.parse(options.body || '{}'); sent.push({url, body});
        if (url === '/api/catalog') return ok(body.kind === 'vehicles' ? veh : D0.SaveDemo.catalog(body.kind, body.inv, 'edit', st.policy));
        if (url === '/api/share_read') return ok(SANR);
        if (url === '/api/studio') return ok(D0.SaveDemo.studio());
        if (url === '/api/patch') return ok({job:'job1'});
        return ok({});
      };
      await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="vehicles"]'); await settle();
      r.click('[data-action="shcOpen"]'); await settle();
      await paste(SANR.code, r);
      return r;
    };
    const add = async r => { r.click('[data-action="shcAddCar"][data-key="paste"]'); await settle(); return deep(r.root.querySelector('.shc-car .shc-msg')); };
    const phonePick = async r => { const n = sent.length; r.click('[data-action="patch"]'); await settle(); const pb = sent.slice(n).filter(x=>x.url === '/api/patch').at(-1); return pb ? (pb.body.changes.find(c=>c.src === 'phone') || {}).pick || null : null; };
    const ADDED = EN.shcCarAdded.replace('{name}', 'Sanchez').split('{button}')[0];
    const tools = r => { const RQ = sel=>r.root.querySelector(sel);
      return {RQ, build:()=>deep(RQ('.studio .st-build')),
        studio:async () => { r.click('[data-action="studioOpen"][data-id="sanchez"]'); await settle(); },
        close:async () => { r.click('[data-action="studioClose"]'); await settle(); },
        // the tab that shows the Spoiler: "mods", or "body" where the Car Studio's tabs go by part group (the car update)
        mod:async h => { r.click(['mods', 'body'].map(k=>`[data-action="studioTab"][data-tab="${k}"]`).find(sel=>r.root.querySelector(sel))); await settle(); r.click(`[data-action="studioMod"][data-slot="Spoiler"][data-h="${h}"]`); await settle(); },
        remove:async () => { r.click('[data-action="scRemove"][data-id="sanchez"]'); await settle(); },
        scAdd:async () => { r.click('[data-action="scOpen"]'); await settle(); r.click('[data-action="scAdd"][data-id="sanchez"]'); await settle(); r.click('[data-action="scClose"]'); await settle(); },
        // to the other save (the demo's has no phone list) and back: the changes start again
        away:async () => { for (const f of ['sdimg_SAVEDATASARC0002', 'sdimg_SAVEDATASARC0001']) { r.click('[data-action="ddToggle"][data-dd="save"]'); await settle(); r.click(`[data-action="pickSlot"][data-value="${f}"]`); await settle(); }
          r.click('[data-action="edCat"][data-cat="vehicles"]'); await settle(); }}; };
    // Add, then Car Studio and Review name the shared build; an own pick replaces it; Prepare sends that pick (Prepare ends a harness)
    { const r = await carHarness(), T = tools(r);
      check((await add(r)).includes(ADDED),'Share codes (shared build): Add puts the Sanchez in');
      await T.studio();
      check(T.build().includes(SHARED) && !T.build().includes('Stock: nothing changed yet') && T.RQ('[data-action="studioReset"]') && !T.RQ('[data-action="studioReset"]').disabled,'Share codes (shared build): Car Studio names the shared build and Reset can clear it');
      await T.close();
      check(deep(r.root).includes('Maibatsu Sanchez (' + SHARED + ')'),'Share codes (shared build): Review names the shared build with the car');
      await T.studio(); await T.mod('5f0a0001');
      check(!T.build().includes(SHARED) && T.build().includes('Spoiler: Spoiler 12'),'Share codes (shared build): a mod picked in Car Studio replaces the shared build, and the build says so');
      await T.close();
      check(JSON.stringify(await phonePick(r)) === JSON.stringify(['sanchez|m=5f0a0001']),'Share codes (shared build): Prepare then sends the own pick, not the shared parts'); }
    // Reset clears it; Remove takes the shared build out with the car: added again by hand, the car goes in plain
    { const r = await carHarness(), T = tools(r);
      await add(r); await T.studio(); r.click('[data-action="studioReset"]'); await settle();
      check(T.build().includes('Stock: nothing changed yet'),'Share codes (shared build): Reset in Car Studio clears the shared build');
      await T.close(); await T.remove();
      check((await add(r)).includes(ADDED),'Share codes (shared build): after Reset and Remove, Add works again');
      await T.remove(); await T.scAdd();
      check(JSON.stringify(await phonePick(r)) === JSON.stringify(['sanchez']),'Share codes (shared build): removed, then added again by hand, the car goes in plain, without the shared parts'); }
    // 0.9.3: a car that leaves the phone list another way (a tick taken off, "Clear") takes its shared build with it, an own
    // build stays; and "Keep plate" is not offered for a car that comes in with a shared build (it is sent without a plate)
    for (const [way, off] of [['a tick taken off', r=>r.dispatch('change', new Element('input', {'data-nv':'sanchez'}, r.doc))], ['Clear', r=>r.dispatch('click', new Element('button', {'data-action':'vehClear'}, r.doc))]]) {
      { const r = await carHarness(), T = tools(r);
        await add(r); off(r); await settle(); const gone = !T.RQ('[data-action="scRemove"][data-id="sanchez"]'); await T.scAdd();
        check(gone && JSON.stringify(await phonePick(r)) === JSON.stringify(['sanchez']),`Share codes (shared build): ${way}, then added again by hand: the car goes in plain, without the shared parts`); }
      { const r = await carHarness(), T = tools(r);
        await T.scAdd(); await T.studio(); await T.mod('5f0a0002'); await T.close(); off(r); await settle(); await T.scAdd();
        check(JSON.stringify(await phonePick(r)) === JSON.stringify(['sanchez|m=5f0a0002']),`Share codes (shared build): ${way}, an own Car Studio build stays for the next tick`); } }
    // a save switch drops a shared build with the changes: the same car added later by hand goes in plain
    { const r = await carHarness(), T = tools(r);
      check((await add(r)).includes(ADDED),'Share codes (shared build): Add before the save switch');
      await T.away(); await T.scAdd();
      const p2 = await phonePick(r);
      check(T.RQ('[data-action="ddToggle"][data-dd="save"]').dataset.value === 'sdimg_SAVEDATASARC0001' && JSON.stringify(p2) === JSON.stringify(['sanchez']),'Share codes (shared build): after a save switch the shared parts are not sent with the same car added by hand (' + JSON.stringify(p2).slice(0, 40) + ')'); }
    // an own Car Studio build is not overwritten by Add. With the car on the list, Add says it is already in your changes
    { const r = await carHarness(), T = tools(r);
      await T.scAdd(); await T.studio(); await T.mod('5f0a0002'); await T.close();
      check((await add(r)).includes(EN.shcCarWhy_picked),'Share codes (shared build): Add on a car that is on the list with your own Car Studio build says it is already in your changes');
      check(JSON.stringify(await phonePick(r)) === JSON.stringify(['sanchez|m=5f0a0002']),'Share codes (shared build): with the car on the list, Prepare sends the own build, not the shared parts'); }
    // ... and with the car off the list again, after a save switch. On the Car Studio with a "mods" tab a build outlives the
    // switch: Add says so and the build stays. Where the tabs go by part group (the car update), a build ends with the save
    // (the page's own rule there, 2026-12-10): nothing is left to keep, so Add works and the shared parts are sent
    { const r = await carHarness(), T = tools(r);
      await T.scAdd(); await T.studio(); const perSave = !T.RQ('[data-action="studioTab"][data-tab="mods"]'); await T.mod('5f0a0002');
      check(T.RQ('[data-action="studioTab"]') && T.build().includes('Spoiler: Spoiler'),'Share codes (shared build): the own build is there before the save switch (Car Studio open, a Spoiler picked)');
      await T.close(); await T.away();
      if (perSave) {
        check((await add(r)).includes(ADDED),'Share codes (shared build): where a Car Studio build ends with the save, Add works after a save switch');
        check(JSON.stringify(await phonePick(r)) === JSON.stringify([SANR.pick]),'Share codes (shared build): where a Car Studio build ends with the save, Prepare then sends the shared parts');
      } else {
        check((await add(r)).includes(EN.shcCarWhy_build),'Share codes (shared build): Add on a car with your own Car Studio build says so and changes nothing');
        await T.scAdd();
        check(JSON.stringify(await phonePick(r)) === JSON.stringify(['sanchez|m=5f0a0002']),'Share codes (shared build): the own build is still the one sent'); } }
    // a shared build is a trial on any car: Review marks it and counts it, also on a car that is not a trial itself
    { const r = await carHarness(veh=>{ Object.assign(veh.items.find(i=>i.id === 'sanchez'), {trial:false}); veh.phone.placementTrial = false; });
      check((await add(r)).includes(ADDED),'Share codes (shared build): Add on a car that is not a trial itself');
      const row = r.root.querySelector('#review-list').querySelectorAll('li').find(li=>deep(li).includes('Maibatsu Sanchez (' + SHARED + ')'));
      check(row && row.querySelector('.trial') && deep(row.querySelector('.trial')).includes(EN.reviewTrial) && deep(r.root.querySelector('.basket-trial')).includes(EN.trialPicked.replace('{n}', '1')),'Share codes (shared build): Review marks a shared build as a trial and counts it, on a car that is not a trial itself'); }
    // why-nots: a full phone list, a car you already have
    { const rf = await carHarness(veh=>{ Object.assign(veh.phone, {rows:veh.phone.limit, cars:veh.phone.limit - 2, room:0, pending:0}); });
      check((await add(rf)).includes(EN.shcCarWhy_full),'Share codes: Add with a full phone list says it is full'); }
    { const ro = await carHarness(veh=>{ veh.items.find(i=>i.id === 'sanchez').owned = true; });
      check((await add(ro)).includes(EN.shcCarWhy_owned),'Share codes: Add of a car you already have says so'); } }
  // ---- real transport: a code with a tracker part, an edition car, a held-back model, what Save Garage's own import says,
  // builds the data marks as tested, a copy that does not happen
  { const D0 = createHarness().sandbox, st = D0.SaveDemo.create('edit').state;
    const tracked = {...JSON.parse(JSON.stringify(picks[0].read)), pick:null, pickWhy:'share_tracker'};
    const good = () => JSON.parse(JSON.stringify(picks[0].read));   // the Sanchez: a pick, and Save Garage takes it
    const SGCASE = {EDITION:{pick:null, pickWhy:'share_edition_car', saveGarage:{refused:'share_edition_car', detail:null}}, HELDBACK:{pick:null, pickWhy:'model_held_back', saveGarage:{refused:'model_held_back', detail:'x'}},
      // 2026-12-11 (F1): the parts check of a pasted car. A part of another car (Save Garage refuses it too), no car of its model, too many unknown parts
      WRONGPART:{pick:null, pickWhy:'share_wrong_part', saveGarage:{refused:'share_wrong_part', detail:'ea9e88a1'}, partsCheck:{n:204, tied:80, only:9, unknown:20, wrong:4, wrongSg:4, refused:'share_wrong_part', detail:'ea9e88a1', ready:false}},
      NOTTHISCAR:{pick:null, pickWhy:'share_not_this_car', partsCheck:{n:50, tied:0, only:0, unknown:50, wrong:0, wrongSg:0, refused:'share_not_this_car', detail:null, ready:false}},
      UNKNOWNPARTS:{pick:null, pickWhy:'share_unknown_parts', partsCheck:{n:201, tied:74, only:2, unknown:87, wrong:0, wrongSg:0, refused:'share_unknown_parts', detail:null, ready:false}},
      SGROW:{saveGarage:{refused:'share_foreign_row', detail:'aaaaaaaa at bbbbbbbb'}}, SGTRACK:{saveGarage:{refused:'share_tracker', detail:null}}, SGNEW:{saveGarage:{refused:HOSTILE, detail:HOSTILE}},
      SGODD:{saveGarage:'share_wrong_part'}, SGNUM:{saveGarage:{refused:7, detail:null}}, SGNULL:{saveGarage:null}, SGPASS:{saveGarage:{refused:null, detail:null}},
      // review 2026-12-11: a plate text in the code AND a fixed plate part among its parts; a plate text alone
      PLATEBOTH:{plate:'ABC 123', placeholder:false, notCarried:{rows:0, plate:true, plateWords:1, name:false, preset:false}},
      PLATETEXT:{plate:'ABC 123', placeholder:false, notCarried:{rows:0, plate:true, plateWords:0, name:false, preset:false}}};
    const r = withShare(createHarness(false)); await flush();
    const ok = x => ({ok:true, json:async()=>JSON.parse(JSON.stringify(x))});
    r.sandbox.fetch = async(url, options = {})=>{
      if (options.method !== 'POST') return ok(st);
      const body = JSON.parse(options.body || '{}');
      if (url === '/api/catalog') return ok(D0.SaveDemo.catalog(body.kind, body.inv, body.kind === 'vehicles' ? 'vehicles' : 'edit', st.policy));
      if (url === '/api/share_read') { const k = Object.keys(SGCASE).find(x=>String(body.text || '').includes(x)); return ok(k ? {...good(), ...SGCASE[k]} : tracked); }
      if (url === '/api/share_picks') return ok({picks:[{id:'t1', kind:'vehicle', name:'Tested build', note:'', trial:false, pic:null, code:SAN, read:picks[0].read, problem:null},
        {id:'t2', kind:'vehicle', name:'Tested, not readable', note:'', trial:false, pic:null, code:'SGV1-x', read:null, problem:'share_checksum'}, D0.SaveDemoShare.picks().picks[1]]});
      return ok({});
    };
    await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="vehicles"]'); await settle();
    r.click('[data-action="shcOpen"]'); await settle();
    await paste(SAN, r);
    { const card = r.root.querySelector('.shc-car'), t = deep(card);
      check(card && t.includes(EN.shcWhy_share_tracker) && !t.includes('share_tracker') && !t.includes(EN.shcWhyOther.split('{code}')[0]) && !r.root.querySelector('[data-action="shcAddCar"][data-key="paste"]'),'Share codes: a code with a part the editor never adds (a tracker) says so in words; no Add'); }
    // a car that is not added says why once, in words: an edition car, a held-back model, and (2026-12-11) the three answers
    // of the parts check (no second line from Save Garage)
    check(new Set(['shcWhy_share_wrong_part', 'shcWhy_share_not_this_car', 'shcWhy_share_unknown_parts', 'shcWhy_share_tracker', 'shcWhy_look_refused'].map(k=>EN[k])).size === 5,'Share codes: the three sentences of the parts check are three different sentences, and not the tracker\'s or the check\'s');
    for (const [mark, key, what] of [['EDITION', 'shcWhy_share_edition_car', 'a car of a game edition'], ['HELDBACK', 'shcWhy_model_held_back', 'a held-back model'],
      ['WRONGPART', 'shcWhy_share_wrong_part', 'a code with a part of another car (Save Garage refuses it too)'], ['NOTTHISCAR', 'shcWhy_share_not_this_car', 'a code that is no car of its model'],
      ['UNKNOWNPARTS', 'shcWhy_share_unknown_parts', 'a code with too many parts no table holds']]) {
      await paste(mark, r);
      const card = r.root.querySelector('.shc-car'), t = deep(card);
      check(card && t.includes(EN[key]) && card.querySelectorAll('.shc-why').length === 1 && !card.querySelector('.shc-sg') && !t.includes(EN.shcWhyOther.split('{code}')[0]) && !r.root.querySelector('[data-action="shcAddCar"][data-key="paste"]'),`Share codes: ${what} says so in words, once; no Add`);
    }
    // what Save Garage's own import says about a car this page still adds: one line above Add, in words
    for (const [mark, key] of [['SGROW', 'shcSg_share_foreign_row'], ['SGTRACK', 'shcSg_share_tracker']]) {
      await paste(mark, r);
      const card = r.root.querySelector('.shc-car'), sg = card && card.querySelector('.shc-sg');
      check(sg && deep(sg).includes(EN[key]) && card.querySelectorAll('.shc-sg').length === 1 && !card.querySelector('.shc-why') && r.root.querySelector('[data-action="shcAddCar"][data-key="paste"]'),`Share codes: a code Save Garage refuses (${key.slice(6)}) says so in words above Add, and can still be added`);
    }
    await paste('SGNEW', r);
    { const card = r.root.querySelector('.shc-car'), sg = card && card.querySelector('.shc-sg');
      check(sg && deep(sg).includes(EN.shcSgOther.replace('{code}', HOSTILE)) && !r.root.querySelector('img') && r.root.innerHTML.includes('&lt;img src=x onerror=alert(1)&gt;') && r.root.querySelector('[data-action="shcAddCar"][data-key="paste"]'),'Share codes: a refusal of Save Garage the page has no words for shows its code as text (markup in it too)'); }
    for (const mark of ['SGODD', 'SGNUM', 'SGNULL', 'SGPASS']) {
      await paste(mark, r);
      const card = r.root.querySelector('.shc-car');
      check(card && !card.querySelector('.shc-sg') && !card.querySelector('.shc-why') && r.root.querySelector('[data-action="shcAddCar"][data-key="paste"]'),`Share codes: no Save Garage line when its verdict is not known or it takes the code (${mark})`);
    }
    await paste('PLATEBOTH', r);
    { const t = deep(r.root.querySelector('.shc-car'));
      check(t.includes(EN.shcLostPlateAny) && !t.includes('ABC 123') && !t.includes(EN.shcLostPlate.split('{plate}')[0]),'Share codes: a code with a plate text and a fixed plate part does not show that text (the game showed the fixed plate): "its own plate; it gets a new one"'); }
    await paste('PLATETEXT', r);
    check(deep(r.root.querySelector('.shc-car')).includes(EN.shcLostPlate.replace('{plate}', 'ABC 123')),'Share codes: a code with a plate text and no fixed plate part names that plate as not carried over');
    await paste(SAN, r);
    r.click('[data-action="shcTab"][data-tab="ready"]'); await settle();
    { const cards = r.root.querySelectorAll('.shc-pick'), n = cards.map(c=>c.querySelectorAll('.trial').length);
      check(cards.length === 3 && n.join() === '1,0,1' && !cards[0].querySelector('.shc-pick-t').querySelector('.trial') && cards[0].querySelector('.shc-car').querySelector('.trial') && cards[2].querySelector('.shc-pick-t').querySelector('.trial') && !cards[2].querySelector('.shc-car').querySelector('.trial')
        && cards[0].querySelector('[data-action="shcAddCar"]') && !cards[1].querySelector('[data-action="shcAddCar"]'),'Share codes: one Trial tag per build that can be added: in its head, or on the code\'s own card when the data marks the build as tested (tags: ' + n.join() + ')'); }
    { let execOk = false, removed = 0;
      r.doc.createElement = tag => Object.assign(new Element(tag, {}, r.doc), {style:{}, select(){}, remove(){ removed++; }});
      r.doc.body = {appendChild(){}}; r.doc.execCommand = () => execOk;
      r.sandbox.navigator.clipboard = {writeText:async()=>{ throw new Error('denied'); }};
      const toasts = () => deep(r.doc.getElementById('toasts'));
      r.click('[data-action="shcCopyPick"][data-i="0"]'); await settle();
      check(toasts().includes(EN.shcCopyFail) && !toasts().includes(EN.shcCopied) && removed === 1,'Share codes: when the clipboard and the hidden-box copy both fail it says the copy failed, never "copied"');
      execOk = true; r.click('[data-action="shcCopyPick"][data-i="0"]'); await settle();
      check(toasts().includes(EN.shcCopied) && removed === 2,'Share codes: a hidden-box copy that works says copied, and the box is removed both times'); } }

  // ---- real transport: an outfit name (label) from another save. The Outfit editor's check refuses a name this save does
  // not use (bad_label; engine/test_share_codes.py shows it on the real saves), so the page gives the outfit the game's own
  // "Outfit" name before the check, as Save Garage's fit does, and says so. A name this save uses is kept.
  { const D0 = createHarness().sandbox, st = D0.SaveDemo.create('edit').state, sent = [];
    const base = D0.SaveDemoShare.read(D0.SaveDemoShare.outfitCode({who:'lucia', outfit:'880274e1'}).code), L = D0.SaveDemo.outfitEditor().characters[0].labels.map(l=>l.hash);
    const named = label => ({...JSON.parse(JSON.stringify(base)), label, labelName:null, target:{...base.target, label}});
    let answer = named('5a23b5d0');
    const r = withShare(createHarness(false)); await flush();
    const ok = x => ({ok:true, json:async()=>JSON.parse(JSON.stringify(x))}), no = (error, detail = '') => ({ok:false, status:409, json:async()=>({error, detail})});
    r.sandbox.fetch = async(url, options = {})=>{
      if (options.method !== 'POST') return ok(st);
      const body = JSON.parse(options.body || '{}'); sent.push({url, body});
      if (url === '/api/catalog') return ok(D0.SaveDemo.catalog(body.kind, body.inv, 'edit', st.policy));
      if (url === '/api/share_read') return ok(answer);
      if (url === '/api/outfit_editor') return ok(D0.SaveDemo.outfitEditor());
      if (url === '/api/outfit_editor_check') { const who = Object.keys(body.edit)[0], slot = Object.keys(body.edit[who].slots)[0];
        return L.includes(body.edit[who].slots[slot].label) ? ok({problems:{[who]:{[slot]:[]}}}) : no('outfit_refused', `Outfit editor (outfit ${who}:${slot}): bad_label`); }
      if (url === '/api/patch') return ok({job:'job1'});
      return ok({});
    };
    await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="clothing"]'); await settle();
    r.click('[data-action="shcOpen"]'); await settle();
    const addOutfit = async () => { await paste('SG1-L-any', r); r.click('[data-action="shcAddOutfit"][data-key="paste"]'); await settle();
      const ck = sent.filter(x=>x.url === '/api/outfit_editor_check').at(-1), place = ck ? Object.keys(ck.body.edit.lucia.slots)[0] : null;
      return {place, sentTo:ck ? ck.body.edit.lucia.slots[place] : null, msg:deep(r.root.querySelector('.shc-outfit .shc-msg'))}; };
    const RENAMED = EN.shcOeRenamed.replace('{name}', EN.shcOutfit), ADDED = EN.shcOeAdded.split('{who}')[0];
    const a1 = await addOutfit();
    check(L.includes('cbe62f7c') && !L.includes('5a23b5d0') && JSON.stringify(a1.sentTo) === JSON.stringify({kits:base.target.kits, label:'cbe62f7c'}),'Share codes (outfit name): a name this save does not use goes to the check as the game\'s own "Outfit" name, the pieces unchanged');
    check(a1.msg.includes(ADDED) && a1.msg.includes(RENAMED),'Share codes (outfit name): the outfit is added and the message says it is called "Outfit" now');
    answer = named('5f04e6e1');
    const a2 = await addOutfit();
    check(L.includes('5f04e6e1') && a2.place !== a1.place && JSON.stringify(a2.sentTo) === JSON.stringify({kits:base.target.kits, label:'5f04e6e1'}) && a2.msg.includes(ADDED) && !a2.msg.includes(RENAMED),'Share codes (outfit name): a name this save uses is kept, and nothing is said about a new name');
    r.click('[data-action="patch"]'); await settle();
    const pb = sent.filter(x=>x.url === '/api/patch').at(-1);
    check(pb && JSON.stringify(pb.body.outfitEditor) === JSON.stringify({lucia:{slots:{[a1.place]:{kits:base.target.kits, label:'cbe62f7c'}, [a2.place]:{kits:base.target.kits, label:'5f04e6e1'}}}}),'Share codes (outfit name): Prepare sends both outfits under the names that were checked');
    let refused = null; try { D0.SaveDemoShare.check(base, a1.place, {kits:base.target.kits, label:'5a23b5d0'}); refused = false; } catch (e) { refused = e.code === 'outfit_refused' && /bad_label/.test(e.detail); }
    let passes = null; try { passes = Array.isArray(D0.SaveDemoShare.check(base, a1.place, {kits:base.target.kits, label:'cbe62f7c'}).problems.lucia[a1.place]); } catch { passes = false; }
    check(refused === true && passes === true,'Share codes (demo): the demo\'s Outfit editor check refuses a name the save does not use, like the engine, and takes "Outfit"'); }
  // ---- review 2026-12-11 (real transport): an own trial outfit (ownTrial: from a share code, not tried on a PS5) is never
  // ticked by "All clothing"; its own tile still takes a tick; the Look book lists it as a Wear now outfit (no Add box of
  // the game's list) with its note, and says that its photo came with the code
  { const D0 = createHarness().sandbox, st = D0.SaveDemo.create('edit').state;
    st.policy = {...st.policy, trials:true};   // as the engine answers since 2026-12-03: trials are open
    const r = withShare(createHarness(false)); await flush();
    const ok = x => ({ok:true, json:async()=>JSON.parse(JSON.stringify(x))});
    r.sandbox.fetch = async(url, options = {})=>{
      if (options.method !== 'POST') return ok(st);
      const body = JSON.parse(options.body || '{}');
      if (url === '/api/catalog') { const c = JSON.parse(JSON.stringify(D0.SaveDemo.catalog(body.kind, body.inv, 'edit', st.policy)));
        if (body.kind === 'outfits' && body.inv === 1) { c.room = 9; for (const i of c.items) if (i.ownTrial) i.pic = 'jason_blue_fur_mascot'; }
        return ok(c); }
      if (url === '/api/wardrobe_list') return ok({items:[]});
      return ok({});
    };
    await r.timeouts.pop().fn(); r.click('[data-action="edCat"][data-cat="clothing"]'); await settle();
    const all = '[data-action="toggleFeature"][data-feature="wardrobe"]';
    r.click(all); for (let k = 0; k < 12; k++) await settle();
    r.click('[data-action="presetWho"][data-who="1"]'); await settle();
    r.click('[data-action="presetTab"][data-tab="normal"]'); await settle();
    const box = i => r.root.querySelector(`[data-preset="${i}"]`), others = [56, 32, 38, 45];   // 35 is on the 18+ tab
    check(r.root.querySelector(all)?.attrs['aria-pressed'] === 'true' && others.every(i=>box(i) && box(i).checked) && box(60) && !box(60).checked && !('disabled' in box(60).attrs),
      'Share codes (own trial outfit): "All clothing" ticks Jason\'s other outfits, never the one from a share code; its own tile stays open');
    { const b = box(60); b.checked = true; r.dispatch('change', b); await settle(); }
    check(box(60) && box(60).checked && others.every(i=>box(i).checked),'Share codes (own trial outfit): ticked by hand on its own tile, where its note shows, it is picked');
    r.click('[data-action="presetTab"][data-tab="book"]'); await settle();
    const row = r.root.querySelectorAll('.lb-row').find(x=>deep(x).includes('Blue Fur Mascot'));
    check(row && /\blb-preset\b/.test(row.attrs.class) && !row.querySelector('[data-npick]') && deep(row).includes('Wear now outfit') && !r.root.querySelector('[data-npick="1060"]'),
      'Share codes (own trial outfit): the Look book lists it as a Wear now outfit, with no Add box of the game\'s outfit list (that the engine never offers it for that list is engine/test_named_outfits.py OWN_TRIAL)');
    r.click('[data-action="lookShow"][data-pic="jason_blue_fur_mascot"]'); await settle();
    { const how = deep(r.root.querySelector('.lb-how')), foot = deep(r.root.querySelector('.lb-foot'));
      check(how.includes('Add it in the Wear now tab.') && how.includes('three of its eight pieces are in no garment list'),'Share codes (own trial outfit): picked in the Look book, its note shows there too');
      check(foot.includes('Photos: our own PS5 screenshots (Blue Fur Mascot: sent with its share code).') && !foot.includes('your own PS5'),'Share codes (own trial outfit): the Look book says that its photo came with the share code, not that it is our own'); } }
  // the demo as it is (no photo for that outfit): the Look book's line about the photos stays as it was
  { const r = withShare(createHarness()); await flush(); r.scenario('outfit_presets'); await settle();
    r.click('[data-action="presetWho"][data-who="1"]'); await settle();
    r.click('[data-action="presetTab"][data-tab="book"]'); await settle();
    const foot = deep(r.root.querySelector('.lb-foot'));
    check(foot.includes('Photos: our own PS5 screenshots. ') && !foot.includes('your own PS5') && !foot.includes('share code') && !deep(r.root.querySelector('.lb')).includes('Blue Fur Mascot'),'Share codes (own trial outfit): without a photo it is not in the Look book, and the line about the photos has no exception (our own screenshots; it never calls them the user\'s)'); }
  // About & credits: where the ready picks and their pictures come from
  { const r = withShare(createHarness()); await flush(); r.scenario('about'); await settle();
    const about = deep(r.root);
    check(about.includes('The two ready cars (Energy Drink Sanchez, N.O.O.S.E Comet) and the outfit Blue Fur Mascot are shared codes that were sent to us, each with its picture.') && about.includes('We do not know who made the codes or took the pictures.')
      && !about.includes('three ready picks') && about.includes('are our own PS5 screenshots, except the photo of Blue Fur Mascot'),'Share codes (About): the two ready cars and the outfit, with their pictures, are named as sent with the codes, maker not known; the mascot photo is not called our own'); }
  // ---- review 2026-12-11: what changes while a check or a car list is still open, and an outfit added twice. share.js
  // itself with a stand-in host (the object app.js hands in), so the moment in between is exact
  { const SC = withShare(createHarness()).sandbox.ShareCodes, S0 = SC._state, tick = () => new Promise(res=>setImmediate(res));
    const el = {dataset:{key:'paste'}}, said = () => S0.msgs.get('paste') || {};
    // (1) Add car: another save is picked while the car list loads
    let sel = 'saveA', release = null; const added = [];
    const host = {MOCK:false, selected:()=>sel, who:['Lucia','Jason'], esc:x=>String(x), icon:()=>'', button:()=>'', t:k=>k, tv:(k, v = {})=>k + JSON.stringify(v), render(){}, blocked:()=>false, request:async()=>({}), toast(){},
      loadCars:()=>new Promise(res=>{ release = res; }), addCar:pick=>{ added.push({save:sel, pick}); return ''; }};
    S0.read = {kind:'vehicle', pick:'cometretro|x=12345678', game:'Comet'};
    SC.action('shcAddCar', el, host); await tick();
    sel = 'saveB'; release(); await tick(); await tick();
    check(!added.length && said().kind === 'bad' && said().text === 'shcWait' && S0.busy === '','Share codes (meanwhile): a car pressed for one save does not go into another save picked while its car list loads; it says to press again');
    sel = 'saveA'; SC.action('shcAddCar', el, host); await tick(); release(); await tick(); await tick();
    check(added.length === 1 && added[0].save === 'saveA' && added[0].pick === 'cometretro|x=12345678' && said().kind === 'ok' && S0.busy === '','Share codes (meanwhile): with the same save still open the car is added');
    // (2) Add outfit: the user changes the very outfit place in the Outfit editor while its check is open
    const oedit = [new Map(), new Map()], sets = []; let answer = null, asked = 0;
    const a = {for:'saveA', loading:false, data:{generic:'cbe62f7c', characters:[{labels:[{hash:'cbe62f7c', name:'Outfit (as the editor shows it)'}], current:{slot:'00000001'},
      slots:[{slot:'00000001', kits:[['aaaaaaaa','bbbbbbbb']]}, {slot:'00000002', kits:[], label:'00000000'}, {slot:'00000003', kits:[], label:'00000000'}, {slot:'00000004', kits:[], label:'00000000'}]}, {}]}};
    const host2 = {...host, oedit, oeState:()=>a, oeLoad:async()=>{}, oeSet:(n, s, next)=>{ sets.push(s.slot); oedit[n].set(s.slot, next); },
      request:(route, body)=>new Promise(res=>{ asked++; const slot = Object.keys(body.edit.lucia.slots)[0]; answer = () => res({problems:{lucia:{[slot]:[]}}}); })};
    S0.msgs.clear(); S0.read = {kind:'outfit', nth:0, who:'lucia', target:{kits:[['11111111','22222222']], label:'5a23b5d0'}, kits:[]};
    SC.action('shcAddOutfit', el, host2); await tick(); await tick();
    const mine = {kits:[['33333333','44444444']], label:'cbe62f7c'};
    oedit[0].set('00000002', mine);   // the user's own change of place 2, made in the Outfit editor while the check is open
    answer(); await tick(); await tick();
    check(asked === 1 && oedit[0].get('00000002') === mine && !sets.length && said().kind === 'bad' && said().text === 'shcOeMoved' && S0.busy === '','Share codes (meanwhile): an outfit place the user changed while its check was open keeps that change; nothing is put over it, and it says so');
    // pressed again: the next free place; the new name is said as the Outfit editor shows it
    SC.action('shcAddOutfit', el, host2); await tick(); await tick(); answer(); await tick(); await tick();
    check(asked === 2 && sets.join() === '00000003' && oedit[0].get('00000002') === mine && oedit[0].get('00000003').label === 'cbe62f7c' && said().kind === 'ok' && said().text.includes('shcOeAdded{') && said().text.includes('shcOeRenamed{"name":"Outfit (as the editor shows it)"}'),'Share codes (meanwhile): pressed again, the outfit goes to the next free place, and its new name is the one the Outfit editor shows');
    // pressed a third time: it is already in the changes under the name it got (no check, no second place)
    SC.action('shcAddOutfit', el, host2); await tick(); await tick();
    check(asked === 2 && sets.length === 1 && oedit[0].size === 2 && said().kind === 'ok' && said().text === 'shcOeSame' && S0.busy === '','Share codes (outfit name): an outfit that got the "Outfit" name is not added a second time (it is already in your changes)');
    // a save whose label list does not name the generic label: the editor calls it "Outfit", so does the message
    a.data.characters[0].labels = []; oedit[0].clear(); sets.length = 0;
    SC.action('shcAddOutfit', el, host2); await tick(); await tick(); answer(); await tick(); await tick();
    check(sets.join() === '00000002' && said().text.includes('shcOeRenamed{"name":"Outfit"}'),'Share codes (outfit name): with no name for it in the save\'s list the new name is said as "Outfit", as the Outfit editor does');
    // ---- second review 2026-12-11: an Add that waits is one run (share.js S.run). A save change, Clear text or a new Read
    // ends it; what comes back after that adds nothing, says nothing and leaves a newer Add alone
    const car1 = {kind:'vehicle', pick:'cometretro|x=12345678', game:'Comet'}, pick0 = {dataset:{key:'pick:0'}};
    // (3) the page shows another save while the car list loads, and no newer Add: nothing is said on the new save's card
    S0.msgs.clear(); S0.open = false; added.length = 0; sel = 'saveA'; SC.zone(host, 'vehicles'); S0.read = car1;
    SC.action('shcAddCar', el, host); await tick();
    { const first = release; sel = 'saveB'; SC.zone(host, 'vehicles'); first(); await tick(); await tick(); }
    check(!added.length && !S0.msgs.size && S0.busy === '','Share codes (meanwhile): after the page shows another save, an Add of the save before adds nothing and says nothing on the new save\'s card');
    // ... and with a newer Add on another card: the old answer does not free the newer Add's button
    sel = 'saveA'; SC.zone(host, 'vehicles'); S0.read = car1; S0.picks = {list:[{read:{kind:'vehicle', pick:'sanchez|x=87654321', game:'Sanchez'}}]};
    SC.action('shcAddCar', el, host); await tick();
    { const first = release; sel = 'saveB'; SC.zone(host, 'vehicles');
      SC.action('shcAddCar', pick0, host); await tick(); const second = release;
      first(); await tick(); await tick();
      check(S0.busy === 'pick:0' && !added.length && !S0.msgs.size,'Share codes (meanwhile): an old Add that comes back does not free the button of a newer Add that is still loading');
      second(); await tick(); await tick(); }
    check(added.length === 1 && added[0].save === 'saveB' && added[0].pick === 'sanchez|x=87654321' && S0.msgs.get('pick:0')?.kind === 'ok' && !S0.msgs.has('paste') && S0.busy === '','Share codes (meanwhile): the newer Add goes into the save that is open, with its message on its own card');
    S0.picks = null;
    // (4) Clear text ends the Add of the code that stood there: its check comes back, or fails, to nothing
    const X = () => ({kind:'outfit', nth:0, who:'lucia', target:{kits:[['11111111','22222222']], label:'cbe62f7c'}, kits:[]});
    const Y = {kind:'outfit', nth:0, who:'lucia', target:{kits:[['55555555','66666666']], label:'cbe62f7c'}, kits:[]};
    let fail = null, loaded = null;
    const host3 = {...host2, request:(route, body)=>route === 'share_read' ? Promise.resolve(Y)
      : new Promise((res, rej)=>{ asked++; const slot = Object.keys(body.edit.lucia.slots)[0]; answer = () => res({problems:{lucia:{[slot]:[]}}}); fail = () => rej({code:'engine_gone'}); })};
    const fresh = () => { oedit[0].clear(); sets.length = 0; S0.msgs.clear(); asked = 0; S0.read = X(); };
    sel = 'saveA'; SC.zone(host3, 'vehicles'); fresh();
    SC.action('shcAddOutfit', el, host3); await tick(); await tick();
    SC.action('shcClearText', el, host3);
    { const freed = S0.busy === '' && S0.read === null; answer(); await tick(); await tick();
      check(asked === 1 && freed && !sets.length && !oedit[0].size && !S0.msgs.size && S0.busy === '','Share codes (meanwhile): Clear text ends an Add that is still being checked: the outfit is not added, and nothing is said under the empty box'); }
    fresh(); SC.action('shcAddOutfit', el, host3); await tick(); await tick();
    SC.action('shcClearText', el, host3); fail(); await tick(); await tick();
    check(asked === 1 && !sets.length && !S0.msgs.size && S0.busy === '','Share codes (meanwhile): a check that fails after Clear text says nothing either');
    // ... and one that still loads the Outfit editor's list asks for no check at all
    { const host5 = {...host3, oeLoad:()=>new Promise(res=>{ loaded = res; })};
      fresh(); SC.action('shcAddOutfit', el, host5); await tick();
      SC.action('shcClearText', el, host5); loaded(); await tick(); await tick();
      check(asked === 0 && !sets.length && !S0.msgs.size && S0.busy === '','Share codes (meanwhile): an Add ended while the Outfit editor\'s list still loads asks for no check'); }
    // ... and so does Read of another text: the first code's check comes back to nothing, and the code that was read can be added
    fresh(); SC.action('shcAddOutfit', el, host3); await tick(); await tick();
    { const old = answer; S0.text = 'another code'; SC.action('shcRead', el, host3); await tick(); await tick();
      old(); await tick(); await tick(); }
    check(asked === 1 && S0.read === Y && !sets.length && !S0.msgs.size && S0.busy === '','Share codes (meanwhile): Read of another text ends the Add of the code before: the new code stands there, and nothing was added');
    SC.action('shcAddOutfit', el, host3); await tick(); await tick(); answer(); await tick(); await tick();
    check(asked === 2 && sets.join() === '00000002' && oedit[0].get('00000002').kits[0][0] === '55555555' && said().kind === 'ok' && S0.busy === '','Share codes (meanwhile): the code that was read after it is the one that is added');
    S0.text = '';
    // (5) a task that starts while the check is open has read the changes as they were: the outfit is not added then
    { let task = false; const host4 = {...host3, blocked:()=>task};
      fresh(); SC.action('shcAddOutfit', el, host4); await tick(); await tick();
      task = true; answer(); await tick(); await tick();
      check(asked === 1 && !sets.length && !oedit[0].size && said().kind === 'bad' && said().text === 'shcCarWhy_blocked' && S0.busy === '','Share codes (meanwhile): a task started while an outfit is checked: the outfit is not added (it would be gone after the task, with no word), and it says to wait');
      task = false; SC.action('shcAddOutfit', el, host4); await tick(); await tick(); answer(); await tick(); await tick();
      check(asked === 2 && sets.join() === '00000002' && said().kind === 'ok' && S0.busy === '','Share codes (meanwhile): pressed again when the task is done, the outfit is added'); }
    // (6) Make a code: an answer that comes when another save is open is not shown there and not copied (third review)
    { let give = null, copies = 0; const key = 'cabcdef12', mk = {dataset:{k:'abcdef12'}};
      const host6 = {...host, copy:async()=>{ copies++; }, request:()=>new Promise(res=>{ give = () => res({code:'SGV1-made-in-save-A'}); })};
      sel = 'saveA'; SC.zone(host6, 'vehicles'); SC.action('shcMakeCar', mk, host6); await tick();
      { const first = give; sel = 'saveB'; first(); await tick(); await tick(); }
      check(!S0.made.get(key)?.code && copies === 0,'Share codes (meanwhile): a code that was being made for one save is not shown or copied when another save is open');
      SC.zone(host6, 'vehicles'); SC.action('shcMakeCar', mk, host6); await tick(); give(); await tick(); await tick();
      check(S0.made.get(key)?.code === 'SGV1-made-in-save-A' && copies === 1,'Share codes (meanwhile): with the same save still open the made code is shown and copied'); } }
  console.log('PASS: Share codes (Trial): card in Vehicles and Clothing, paste a code (car, outfit, bad codes), ready builds with pictures, make a code, phone pick and Outfit editor path, hostile text, 10 languages.');
}
