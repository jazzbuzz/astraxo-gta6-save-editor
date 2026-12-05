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
function createHarness(mock = true, storage = new Map(), failStartup = false) {
  const doc = {activeElement:null,title:'',documentElement:new Element('html')};
  const root = new Element('div',{id:'app'},doc);
  doc.getElementById = id=>id === 'app' ? root : root.querySelector('#'+id);
  doc.querySelector = s=>root.querySelector(s);
  let fetches = [], intervals = [], timeouts = [], now = 1795400000000;
  const sandbox = {localStorage:{getItem:k=>storage.get(k) ?? null,setItem:(k,v)=>storage.set(k,v)},navigator:{language:'zh-CN'},confirm:()=>true,document:doc,location:{search:mock ? '?mock=1' : ''},URLSearchParams,AbortSignal,console,
    Date:class extends Date { static now() { return now; } },
    setTimeout:(fn,ms)=>{timeouts.push({fn,ms});},setInterval:(fn,ms)=>{intervals.push({fn,ms});},
    fetch:async(url,options = {})=>{
      fetches.push({url,options});
      if (mock) throw new Error('NETWORK FORBIDDEN IN MOCK');
      assert.equal(options.method || 'GET','GET','No POST allowed during selftest');
      if (failStartup) throw new Error('Simulated startup failure');
      return {ok:true,json:async()=>sandbox.SaveDemo.create('edit').state};
    },addEventListener:()=>{}
  };
  sandbox.window = sandbox;
  const context = vm.createContext(sandbox);
  for (const file of ['i18n.js','locales.js','ps5-paths.js','mock.js','app.js']) new vm.Script(fs.readFileSync(path.join(here,file),'utf8'),{filename:file}).runInContext(context);
  function dispatch(type,target,extra = {}) { assert.ok(target,`Missing ${type} target`); if (target.disabled && type === 'click') return; for (const fn of root.listeners[type] || []) fn({target,preventDefault(){},...extra}); }
  function scenario(id) { const select = doc.getElementById('scenario'); select.value = id; dispatch('change',select); }
  function language(id) { const select = doc.getElementById('language'); select.value = id; dispatch('change',select); }
  const click = selector=>dispatch('click',root.querySelector(selector));
  return {sandbox,root,doc,fetches,intervals,timeouts,dispatch,scenario,language,click,storage,advance:ms=>{now += ms;intervals.forEach(t=>t.fn());}};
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
    check((app.match(/\bsetTimeout\s*\(/g) || []).length === 1,'app.js keeps exactly one setTimeout (the state poll)'); }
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
  // Packages: a tier turns features on; each feature can then be turned on or off by itself.
  const ticked = () => h.root.querySelectorAll('[data-car]').filter(b=>'checked' in b.attrs && !('disabled' in b.attrs)).length;
  const gunBoxes = () => h.root.querySelectorAll('[data-gun]'), reviewHas = s => h.doc.getElementById('review-list').querySelectorAll('b').some(b=>b.textContent === s);
  check(h.root.querySelectorAll('.tier-card').length === 4,'Packages: four tier cards');
  // 0.5.1 (owner: "when we load any save should be minimzae and we can expand it"): New features starts closed for each save
  { const z = h.root.querySelector('.trial-zone'), hd = h.root.querySelector('[data-action="trialZone"]');
    check(z && z.matches('.closed') && !h.root.querySelector('.trial-list') && !h.root.querySelector('.prop-panel') && !h.root.querySelector('.up-panel') && hd && hd.attrs['aria-expanded'] === 'false' && h.root.querySelector('.tz-count').textContent === '7' && h.root.querySelector('.tz-toggle').textContent === 'Open' && !h.root.querySelector('.tz-on') && h.root.querySelectorAll('.feature').length === 13,'New features: closed when a save loads (its head shows the count and an Open pill)'); }
  h.click('[data-action="trialZone"]');
  check(h.root.querySelector('.trial-zone').matches('.open') && h.root.querySelector('[data-action="trialZone"]').attrs['aria-expanded'] === 'true' && h.root.querySelector('[data-action="trialZone"]').attrs['aria-controls'] === 'tz-body' && h.doc.getElementById('tz-body') && h.root.querySelector('.tz-toggle').textContent === 'Hide','New features: Open shows them (the pill says Hide)');
  check(h.root.querySelectorAll('.feature').length === 20 && h.root.querySelector('[data-feature="money"]') && h.root.querySelector('[data-feature="variants"]') && h.root.querySelector('[data-feature="goldcamo"]') && h.root.querySelector('[data-feature="cheats"]') && h.root.querySelector('[data-feature="properties"]') && h.root.querySelector('[data-feature="upgrades"]'),'Packages: one toggle per feature this save has (no skill rows; money and trophies & challenges included; 2026-12-05 + tracker and criminal profile trials; 2026-12-04 + weapon variants, garages and car upgrades trials, + gold plating + camo trial; 0.5.1 + cheats trial)');
  check(h.root.querySelectorAll('.prop-row').length === 18 && h.root.querySelectorAll('.prop-pick').length === 6,'Garages & properties: all 18 garages listed, the 6 not owned can be picked');
  check(h.root.querySelectorAll('.up-row').length === 13 && h.root.querySelectorAll('.up-chip').length === 39 && h.root.querySelectorAll('[data-action="upPick"]').length === 19 && h.root.querySelectorAll('.have').length === 20 && h.root.querySelector('[data-action="upAll"]'),'Car upgrades: the 13 parked garage cars listed, 19 upgrades to pick, 20 shown as fitted, and Upgrade all parked cars');
  { const z = h.root.querySelector('.trial-zone'); check(z && z.querySelectorAll('.feature').length === 7 && z.querySelector('[data-feature="cheats"]') && z.querySelector('[data-feature="goldcamo"]') && z.querySelector('[data-feature="upgrades"]') && z.querySelector('[data-feature="tracker"]') && z.querySelector('[data-feature="profile"]') && z.querySelector('[data-feature="variants"]') && z.querySelector('[data-feature="properties"]') && !h.root.querySelectorAll('.feature-list').filter(l=>!l.attrs.class.includes('trial-list')).some(l=>l.querySelector('.trial-feat')), 'Packages: trial features in their own New features group, none mixed into the main list'); }
  { const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : ''; const pf = h.root.querySelectorAll('.feature').find(f=>f.attrs['data-feature'] === 'profile' || f.querySelector('[data-feature="profile"]')); check(pf && pf.querySelector('.trial-chip') && dp(pf).includes('Lucia') && dp(pf).includes('Jason'), 'Criminal profile: its own toggle with a Trial chip, naming Lucia and Jason'); }
  { const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : ''; const tf = h.root.querySelectorAll('.feature').find(f=>f.attrs['data-feature'] === 'tracker' || f.querySelector('[data-feature="tracker"]')); check(tf && tf.querySelector('.trial-chip') && dp(tf).includes('Advanced trackers removable'), 'Tracker removal: its own toggle with a Trial chip'); }
  h.click('[data-action="trialZone"]');
  check(h.root.querySelector('.trial-zone').matches('.closed') && !h.root.querySelector('.trial-list') && !h.root.querySelector('.prop-panel') && h.root.querySelectorAll('.feature').length === 13 && h.root.querySelector('.tz-toggle').textContent === 'Open','New features: Hide folds them again');
  h.click('[data-action="trialZone"]'); h.click('[data-action="toggleFeature"][data-feature="goldcamo"]'); h.click('[data-action="trialZone"]');
  { const on = h.root.querySelector('.tz-on'); check(h.root.querySelector('.trial-zone').matches('.closed') && on && on.textContent === '1 on','New features: while closed, its head says how many are on'); }
  h.click('[data-action="trialZone"]'); h.click('[data-action="toggleFeature"][data-feature="goldcamo"]');
  check(!h.root.querySelector('.tz-on') && h.root.querySelector('.trial-list') && !h.root.querySelector('[data-feature="goldcamo"]').matches('.on'),'New features: turned off again (open for the checks below)');
  { const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : ''; const vf = h.root.querySelectorAll('.feature').find(f=>f.attrs['data-feature'] === 'variants' || f.querySelector('[data-feature="variants"]')); check(vf && dp(vf).includes('also fixes 1 other save of this account'), 'Weapon variants: says it also fixes the other save of this account that hides variants'); }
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
  h.click('[data-action="pickTier"][data-tier="t1"]');
  check(h.root.querySelector('[data-money="inv:0:329"]').value === '25,000,000','Tier 1: BuckMe Checking + Savings total exactly $25M');
  check(h.root.querySelectorAll('.feature.on.full').length === 0 && h.root.querySelectorAll('.feature.on').every(b=>!('disabled' in b.attrs)),'Tier 1: no feature that is already full is ticked');
  check(h.root.querySelector('[data-money="inv:1:303"]').value === '12,500' && h.root.querySelector('[data-money="inv:0:303"]').value === '20,000','Tier 1: cash left as it is');
  check(gunBoxes().length === 6 && gunBoxes().every(b=>'checked' in b.attrs) && reviewHas('+5') && reviewHas('+3'),'Tier 1: every weapon for both characters');
  check(h.root.querySelector('[data-money="ammotypes:1:0"]').value === '21','Tier 1: all ammo types');
  check(h.root.querySelector('[data-money="fog:0:0"]').value === '42','Tier 1: map left as it is');
  check(ticked() === 2,'Tier 1: cars fill the 2 free garage spots, no more');
  check(h.root.querySelector('[data-money="inv:0:332"]').value === '5,000','Tier 1: unidentified item untouched');
  h.click('[data-action="toggleFeature"][data-feature="weapons"]');
  check(gunBoxes().filter(b=>'checked' in b.attrs).length === 1 && !reviewHas('+5') && !reviewHas('+3'),'Feature off: weapons back to what the save has');
  check(h.root.querySelector('[data-money="wardrobe:0:0"]').value === '2,060','Feature off: the other features stay on');
  h.click('[data-action="toggleFeature"][data-feature="map"]');
  check(h.root.querySelector('[data-money="fog:0:0"]').value === '888','Feature on by itself: map revealed');
  h.click('[data-action="pickTier"][data-tier="t4"]');
  check(h.root.querySelector('[data-money="inv:0:329"]').value === '999,999,999' && h.root.querySelector('[data-feature="money"]').attrs['aria-pressed'] === 'true','Tier 4: $1B asked, one account holds at most 999,999,999');
  check(h.root.querySelector('[data-feature="cheats"]').attrs['aria-pressed'] === 'false' && h.root.querySelector('[data-feature="trophies"]').attrs['aria-pressed'] === 'true' && reviewHas('62'),'Tier 4: the Cheats trial is not ticked, but All trophies still gives the cheat set (62)');
  h.click('[data-action="toggleFeature"][data-feature="money"]');
  check(h.root.querySelector('[data-money="inv:0:329"]').value === '5,000','Money off: BuckMe back to what the save has');
  h.click('[data-action="toggleFeature"][data-feature="money"]');
  check(h.root.querySelector('[data-money="inv:0:329"]').value === '999,999,999','Money on again: the tier amount');
  check(gunBoxes().every(b=>'checked' in b.attrs) && ticked() === 2,'Tier 4: weapons back on, cars still capped by free spots');
  check(h.root.querySelectorAll('.tier-card').filter(c=>(c.attrs.class || '').includes('active')).length === 1,'Tier 4: only its card is highlighted');
  // Character features: Tier 2 = Tier 1 + max stats (240 health, armor, Focus meter); Tier 3 adds Hot Together, a cleared
  // death & arrest record and scars & grime removed. The record and scars have no typed row: they are switched in Packages.
  const val = k => h.root.querySelector(`[data-money="${k}"]`)?.value;
  const reviewSays = s => h.doc.getElementById('review-list').querySelectorAll('span').some(x=>x.textContent.includes(s));
  h.click('[data-action="pickTier"][data-tier="t1"]');
  check(val('health:0:0') === '130' && val('armour:0:0') === '0' && val('focus:0:0') === '50' && val('relationship:0:0') === '50','Tier 1: health, armor, Focus and relationship left as they are');
  h.click('[data-action="pickTier"][data-tier="t2"]');
  check(val('health:0:0') === '240' && val('armour:0:0') === '150' && val('armour:1:0') === '150' && val('focus:0:0') === '100' && val('focus:1:0') === '100','Tier 2: 240 health, full armor, full Focus meters');
  check(val('relationship:0:0') === '50' && !reviewHas('Clear') && !reviewHas('Remove'),'Tier 2: relationship, record and scars untouched');
  check(val('collect:0:0') === '44','Tier 2: collectibles untouched');
  h.click('[data-action="pickTier"][data-tier="t3"]');
  check(val('relationship:0:0') === '100','Tier 3: relationship to 100');
  check(val('collect:0:0') === '1,607' && reviewHas('1,607'),'Tier 3: every findable collectible (1,607)');
  check(reviewHas('Repair'),'Cars feature: repairs the garage info of cars an older version added');
  check(reviewHas('Clear') && reviewHas('Remove'),'Tier 3: record cleared, scars & grime removed');
  check(reviewSays('Hot Together'),'Tier 3: review names the Hot Together level');
  check(!h.root.querySelector('[data-money="record:0:0"]') && !h.root.querySelector('[data-money="clean:0:0"]'),'Record and scars: no typed row');
  check(h.root.querySelector('[data-feature="record"]').querySelectorAll('small').some(x=>x.textContent.includes('10 deaths, 2 arrests')),'Record: the feature shows the deaths and arrests it clears');
  h.click('[data-action="toggleFeature"][data-feature="record"]');
  check(!reviewHas('Clear') && reviewHas('Remove'),'Feature off: record as the save has it, scars still removed');
  h.click('[data-action="toggleFeature"][data-feature="health"]');
  check(val('health:0:0') === '130' && val('armour:0:0') === '0' && val('armour:1:0') === '150' && val('focus:0:0') === '100','Feature off: health and armor back, Focus meter stays full');
  h.click('[data-action="pickTier"][data-tier="t4"]');
  check(val('health:0:0') === '240' && val('relationship:0:0') === '100' && reviewHas('Clear') && reviewHas('Remove'),'Tier 4: every character feature on');
  check(!h.doc.getElementById('advanced').open,'Advanced collapsed by default');
  // Preloads (2026-12-04): save the user's own picks, Undo all, load them back; the money is exactly what was typed
  { const typed = h.root.querySelector('[data-money="inv:0:329"]'); typed.value = '10,000,000'; h.dispatch('input',typed); }
  h.click('[data-action="preloadNew"]');
  check(h.root.querySelector('#preload-name') && h.root.querySelector('[data-action="preloadSave"]'),'Preloads: Save my picks asks for a name');
  h.click('[data-action="preloadSave"]');
  check(h.root.querySelectorAll('.preload-card').length === 1 && h.root.querySelector('.preload-card').querySelectorAll('span').some(x=>x.textContent.includes('$10M money')),'Preloads: the saved preload shows its money');
  h.click('[data-action="resetAll"]');
  check(h.root.querySelector('[data-money="inv:0:329"]').value === '5,000','Preloads: Undo all puts the save back');
  h.click('[data-action="preloadUse"]');
  check(h.root.querySelector('[data-money="inv:0:329"]').value === '10,000,000' && h.root.querySelectorAll('.preload-card').some(c=>(c.attrs.class || '').includes('active')),'Preloads: loading one sets BuckMe to exactly the saved $10M');
  check(h.root.querySelector('[data-feature="health"]').attrs['aria-pressed'] === 'true','Preloads: the saved features come back on');
  h.click('[data-action="tiersToggle"]');
  check(!h.root.querySelector('.tier-card') && h.root.querySelector('.preload-card'),'Preloads: Hide tiers leaves only the preloads');
  h.click('[data-action="tiersToggle"]');
  check(h.root.querySelectorAll('.tier-card').length === 4,'Preloads: Show tiers brings the tiers back');
  h.click('[data-action="preloadDel"]'); h.click('[data-action="preloadDel"]');
  check(!h.root.querySelector('.preload-card'),'Preloads: delete asks once more, then removes it');
  h.click('[data-action="pickTier"][data-tier="t4"]');
  // Save Swap: list every downloaded save by PS5 user, pick one, swap it into this user's slot (then Upload as usual).
  check(!h.root.querySelector('[data-swap]') && h.root.querySelector('[data-action="swapLoad"]'),'Save Swap: list loads on demand');
  h.click('[data-action="swapLoad"]');
  // 2026-12-05, the owner: only the source in use shows; the other users and folders wait behind "Show all"
  check(h.root.querySelectorAll('[data-swap]').length === 2 && h.root.querySelectorAll('.swap-chip').length === 1 && h.root.querySelector('[data-action="swapShowAll"]') && h.root.querySelector('.swap-guide'),'Save Swap: saves grouped by user (Friend_99 first: 2 saves), other sources hidden, a line says to pick one');
  h.click('[data-action="swapShowAll"]');
  check(h.root.querySelectorAll('.swap-chip').length === 2 && h.root.querySelector('.swap-tab-all'),'Save Swap: Show all lists every user and folder, and All saves');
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
    h.click('[data-action="swapInfo"][data-id="demo-swap-3"]'); h.click('[data-action="swapInfoPick"]');
    check(!q('.si-card') && 'checked' in q('[data-swap="demo-swap-3"]').attrs && q('[data-action="swap"]'),'info card: Pick this save picks it for the swap');
  }
  { const z = h.root.querySelector('.trial-zone'); if (z && z.matches('.closed')) h.click('[data-action="trialZone"]'); check(h.root.querySelector('.trial-zone')?.matches('.open'),'New features: open before another save is picked'); }
  h.click('[data-action="ddToggle"][data-dd="save"]');
  h.click('[data-action="pickSlot"][data-value="sdimg_SAVEDATASARC0002"]');
  check(h.root.querySelector('.swap-done'),'Save Swap: a swapped save says what it holds now');
  h.click('[data-action="ddToggle"][data-dd="save"]');
  h.click('[data-action="pickSlot"][data-value="sdimg_SAVEDATASARC0001"]');
  check(!h.root.querySelector('.swap-done'),'Save Swap: no banner on a save that was not swapped');
  { const z = h.root.querySelector('.trial-zone'); check(z && z.matches('.closed') && !h.root.querySelector('.trial-list'),'New features: closed again when another save is picked'); }
  h.click('[data-action="resetAll"]');
  // Cars card: an owned car stays ticked and locked; Select all ticks only as many cars as there are free garage spots.
  const carBoxes = () => h.root.querySelectorAll('[data-car]'), on = b => 'checked' in b.attrs, off = b => 'disabled' in b.attrs;
  check(carBoxes().length === 4 && carBoxes().filter(b=>on(b) && off(b)).length === 1,'Cars: the owned car is ticked and locked');
  h.click('[data-action="carsAll"]');
  check(carBoxes().filter(b=>on(b) && !off(b)).length === 2,'Cars: Select all ticks the 2 free garage spots');
  check(carBoxes().filter(b=>!on(b)).every(off),'Cars: no more cars than free spots');
  check(h.doc.getElementById('review-list').querySelectorAll('li').length >= 2,'Cars: review lists the added cars');
  h.click('[data-action="carsNone"]');
  check(carBoxes().filter(on).length === 1,'Cars: Clear unticks the cars it added');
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
  { // 2026-12-04 (a user's idea): the Upload page lists every prepared save and offers to change another one too
    const dp = el => el ? el.textContent + ' ' + el.children.map(dp).join(' ') : '';
    const ps = h.root.querySelector('.prepared-saves');
    check(ps && ps.querySelectorAll('li').length >= 1 && /go(es)? up/.test(dp(ps)),'Upload page lists the prepared saves');
    check(ps.querySelector('[data-action="editAgain"]') && /Change another save too/.test(dp(ps)),'Upload page offers Change another save too');
    h.click('.prepared-saves [data-action="editAgain"]');
    check(/Pick another save to change it too/.test(dp(h.root)),'Change another save too goes back to edit and says every prepared save goes up together');
    check(!h.root.querySelector('.prepared-saves') && h.root.querySelector('[data-action="toUpload"]'),'Back on the edit page, with Go to upload');
    h.click('[data-dd="save"]'); check(/Prepared/.test(dp(h.root.querySelector('.dd-menu'))),'The save list marks a prepared save'); h.click('[data-dd="save"]');
    h.click('[data-action="toUpload"]'); check(h.root.querySelector('.prepared-saves'),'Go to upload shows the prepared saves again');
  }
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
  console.log(`PASS: ${scenarios.length} scenarios × 10 languages; ${assertions} assertions.`);
  console.log('PASS: HTML structure, JavaScript parsing, mock isolation, controls, validation, countdown, and normal GET-only startup.');
  console.log('NOT CHECKED: browser layout and real-console operations. No network requests were made.');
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
    check(confirmations === 1 && h.root.querySelector('[data-action="pickTier"]'),`${lang}: cancel keeps app running`);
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

    // Package + Undo all + toast
    h.click('[data-action="pickTier"][data-tier="t2"]');
    check(h.root.querySelector('[data-money]').value === '100,000,000',`${lang}: Tier 2 brings BuckMe to exactly $100M`);
    check(h.root.querySelectorAll('.toast').length >= 1,`${lang}: picking a tier shows a toast`);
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
  check(/packages, unlocks or amounts/.test(h.sandbox.UI_COPY.en.editDesc),'The edit description names packages, unlocks and amounts');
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
  { const keys = ['noIpv6','noIpv6Desc','uploadChangedTitle','uploadAgain','restoreHint','restoreHintAny','savesLabel','savesUnlimited','savesOff','savesLeftOne','savesLeft','savesOffNote','savesNoneNote','savesUnlimitedNote','savesRule','savesOffRule','histSaveUsed','histOutside','errors.save_unreadable','errors.upload_changed','scenarios.no_ipv6','scenarios.history','scenarios.saves_off_free'];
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
  console.log('PASS: 0.3.2 engine page work (no_ipv6, save_unreadable, upload_changed with Restore original, the saves line by the engine\'s rule, History paid / notOwn).');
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
async function catalogChecks() {
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const D = createHarness().sandbox.SaveDemo, EN = createHarness().sandbox.UI_COPY.en;
  // static rules: the new stylesheet is linked, and like styles.css it holds no web address, url( or @import; the credit
  // label rule is at least 11px and no rule (media queries included) hides, dims or re-cases it
  { const html = fs.readFileSync(path.join(here,'index.html'),'utf8'), css = fs.readFileSync(path.join(here,'catalog.css'),'utf8'), styles = fs.readFileSync(path.join(here,'styles.css'),'utf8');
    check(/<link rel="stylesheet" href="catalog\.css">/.test(html) && html.indexOf('catalog.css') > html.indexOf('styles.css'),'index.html loads catalog.css after styles.css');
    check(!/http|url\(|@import/i.test(css),'catalog.css: no web address, url( or @import');
    const rules = [...(css + styles).replace(/\/\*[\s\S]*?\*\//g,'').matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(m=>[m[1].trim(),m[2]]);
    // 2026-12-03, the owner: no source label on the pictures (the sources are named in About & credits)
    check(rules.length > 0,'catalog.css and styles.css parse into rules'); }
  const app = fs.readFileSync(path.join(here,'app.js'),'utf8');
  check(!/class="pic-credit"/.test(app),'no picture draws a source label (owner, 2026-12-03: the sources are in About & credits)');
  check((app.match(/<image href=/g) || []).length === 3 && /function picBox\(/.test(app) && /const ptImg = f => PT_FILES\.has\(f\)/.test(app),'one function (picBox) writes every picture; the brand mark and ptImg (the two dyln paintings) are the only other images');
  check((app.match(/PT_FILES = new Set\(\[([^\]]*)\]\)/) || [])[1] === "'dyln-lucia.webp','dyln-jason.webp'" && (app.match(/ptImg\('/g) || []).length === 2,'ptImg shows only the two dyln paintings (owner got the artist’s permission 2026-12-05; credit in About & credits)');
  check(/by dyln \(@houseofdyln\)/.test(app),'About & credits names dyln for the Lucia and Jason paintings');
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
      check(!/http/i.test(deep(q('.main-card'))),`${lang}/${id}: no web address in the page`);
    } }
  h.language('en');
  // ---- Vehicles: the phone list (user build: trials locked), 16 cars, room 5 (35 rows of 40), akane and avarus picked
  h.scenario('vehicles');
  const phone = () => q('#veh-phone'), tiles = () => phone().querySelectorAll('.pic-tile'), tile = id => tiles().find(t=>t.querySelector(`[data-nv="${id}"]`) || t.querySelector(`image[href^="pic/v/${id}.webp"]`));
  check(q('[data-action="unlockTab"][data-tab="vehicles"]').attrs['aria-selected'] === 'true' && label(inside('tab-vehicles','span')) === 'Vehicles','Vehicles: the first tab, open');
  check(inside('tab-tattoos','span') && label(inside('tab-tattoos','span')) === 'Tattoos' && !qa('.unlock-tab span').some(s=>label(s) === 'Cars'),'Tabs: Cars became Vehicles and the 0.3.x Outfits tab is Tattoos');
  check(qa('.unlock-tab span').map(label).join('|') === 'Vehicles|Weapons|Clothing|Outfits|Tattoos|Trophies & challenges','Tabs in the plan order: Vehicles, Weapons, Clothing, Outfits, Tattoos, Trophies & challenges');
  check(qa('[data-action="vehWay"]').map(b=>b.dataset?.way || b.attrs['data-way']).join('|') === 'phone|garage|mine' && q('[data-action="vehWay"][data-way="phone"]').attrs['aria-pressed'] === 'true','Vehicles: Phone list, Garage copies and Your cars, the phone list shown');
  { const see = q('[data-action="seeMine"]');   // 0.5.1 (owner: "how i know what my phone scooter app have cars?")
    check(see && see.closest('#veh-bar') && label(see) === 'See your cars','Phone list: See your cars in its bar');
    h.click('[data-action="seeMine"]');
    check(q('[data-action="vehWay"][data-way="mine"]').attrs['aria-pressed'] === 'true' && !('hidden' in q('#veh-mine').attrs) && 'hidden' in q('#veh-phone').attrs && deep(q('#veh-mine')).includes('Every car this save has now'),'See your cars opens Your cars (every car this save has, with Replace)');
    h.click('[data-action="vehWay"][data-way="phone"]');
    check(q('[data-action="vehWay"][data-way="phone"]').attrs['aria-pressed'] === 'true','Back on the phone list'); }
  check(tiles().length === 16 && phone().querySelectorAll('image').length === 15 && !phone().querySelector('.pic-credit'),'Phone list: 16 cars, 15 with a picture, no labels on them');
  { const p = tile('pulsebike'); check(p && !p.querySelector('image') && !p.querySelector('.pic-credit') && deep(p).includes(EN.picNone),'Pulsebike: no picture, no label, "No picture yet"'); }
  check(phone().querySelectorAll('.trial').length === 10,'Trial badges on the 10 trial cars (the owned Emerus has none)');
  { const e = tile('emerus'), box = e.querySelector('[data-nv="emerus"]'); check(box && box.checked && box.disabled && deep(e).includes(EN.catOwned) && !e.querySelector('.trial'),'Emerus: Owned, ticked, locked, no Trial badge'); }
  check(tiles().filter(t=>t.querySelector('.locked')).length === 10 && !phone().querySelector('[data-nv="chino"]'),'User build: a trial car shows its badge but has no box (locked)');
  check(q('[data-action="hideTrials"]').attrs['aria-pressed'] === 'false' && !q('[role="switch"]'),'Hide trials: a button with aria-pressed, no switch role');
  h.click('[data-action="hideTrials"]');
  check(tiles().length === 6 && q('[data-action="hideTrials"]').attrs['aria-pressed'] === 'true','Hide trials leaves the 6 cars that are not trials (the owned Emerus stays)');
  h.click('[data-action="hideTrials"]');
  const room = () => label(inside('veh-bar','.cat-room')), nums = () => allIn('veh-bar','.cat-num').map(deep).map(s=>s.replace(/\s+/g,''));
  check(room() === 'Room on the phone list: 3 more' && nums().join('|') === '35/40|37/40','Room 5, 2 picked: 3 more; cars 35 of 40, rows 37 of 40 after this');
  for (const id of ['alvinov1','buccaneer','pulsebike']) { const b = q(`[data-nv="${id}"]`); b.checked = true; h.dispatch('change',b); }
  check(room() === 'The phone list is full (40 of 40).' && nums()[1] === '40/40','Five picks fill the room: "The phone list is full (40 of 40)."; rows 40 of 40');
  check(tiles().filter(t=>t.querySelector('[data-nv]') && !t.querySelector('[data-nv]').checked).every(t=>t.querySelector('[data-nv]').disabled),'Full: every box not ticked is locked');
  { const r = q('[data-nv="emerus"]'); r.attrs.disabled = undefined; delete r.attrs.disabled; r.checked = true; h.dispatch('change',r); check(room() === 'The phone list is full (40 of 40).' && label(inside('tab-vehicles','small')).includes('5'),'A change event on a locked box adds nothing (the handler checks the room and owned itself)'); }
  { const items = h.doc.getElementById('review-list').querySelectorAll('li').map(deep).join(' ');
    check(items.includes(EN.reviewVehicles) && items.includes('+5') && /Items for Lucia: 5,786 now, new things add 5 \(allowed up to 5,832\)/.test(items),'Review: "Vehicles to the phone list +5" and Lucia\'s Items line'); }
  // a Garage copy ticked takes phone room too (the engine adds it first), and Prepare waits while the picks pass the room
  { const g = q('[data-car="car:0:19"]'); g.checked = true; h.dispatch('change',g); }
  check(/^Your picks go past the room by 1/.test(room()) && q('[data-action="patch"]').disabled && q('#cat-error'),'A garage copy ticked after five picks: the picks pass the room by 1 and Prepare waits, saying why');
  check(deep(q('#veh-bar')).includes('Includes garage copies you ticked: 1'),'The bar says the ticked garage copies count');
  { const g = q('[data-car="car:0:19"]'); g.checked = false; h.dispatch('change',g); }
  check(room() === 'The phone list is full (40 of 40).' && !q('[data-action="patch"]').disabled,'Untick it: full again, Prepare back');
  // search: name, maker, class (English and the current language); words ANDed; '95 keeps its digits; nothing left = nothing
  h.click('[data-action="vehClear"]');
  const search = q('#veh-search'), type = s => { search.value = s; h.dispatch('input',search); }, shown = () => tiles().map(t=>deep(t.querySelector('.pic-name')).trim());
  type('GROTTI'); check(shown().length === 1 && shown()[0] === "'95 Grotti Cheetah",'Search "GROTTI" finds the \'95 Grotti Cheetah');
  check(q('#veh-search') === search,'Typing repaints the grid only: the search box is the same element');
  type("'95"); check(shown().join() === "'95 Grotti Cheetah",'Search "\'95" finds it too');
  type('helicopter'); check(shown().join() === 'Buckingham Police Maverick','Search "helicopter" (class) finds the Police Maverick');
  type('declasse akane'); check(shown().join() === 'Declasse Akane','Words are ANDed');
  type('zzz'); check(!tiles().length && deep(q('#veh-grid-box')).includes(EN.catNone),'Search "zzz": "Nothing matches"');
  type('・・'); check(!tiles().length,'A query with no letter or digit matches nothing');
  h.language('de'); { const s = q('#veh-search'); s.value = 'Hubschrauber'; h.dispatch('input',s); check(shown().join() === 'Buckingham Police Maverick','German: "Hubschrauber" finds the Police Maverick'); }
  h.language('ru'); { const s = q('#veh-search'); s.value = 'вертолёт'; h.dispatch('input',s); check(shown().join() === 'Buckingham Police Maverick','Russian: "вертолёт" (Cyrillic) finds the Police Maverick'); }
  h.language('ja'); { const s = q('#veh-search'); s.value = 'ヘリ'; h.dispatch('input',s); check(shown().join() === 'Buckingham Police Maverick','Japanese: "ヘリ" finds the Police Maverick'); }
  h.language('en');
  // the change handlers check the rules themselves: a locked trial (no box at all) and a full list refuse a forced event
  h.scenario('vehicles');
  const picks = () => label(inside('tab-vehicles','small'));
  h.dispatch('change',{id:'',dataset:{nv:'chino'},checked:true});
  check(picks() === 'Picked: 2','A forced change event for a locked trial car adds nothing');
  h.scenario('test_mode');
  for (const id of ['avarus','alvinov1','buccaneer','montagne_police']) { const b = q(`[data-nv="${id}"]`); b.checked = true; h.dispatch('change',b); }
  check(/^The phone list is full|^Room on the phone list: 0/.test(room()) || room() === 'The phone list is full (40 of 40).' || q('#veh-bar').attrs.class.includes('full'),'Test mode: the picks fill the room');
  { const before = picks(), b = q('[data-nv="comet7"]'); check(b.disabled,'Full: the rest are locked'); delete b.attrs.disabled; b.checked = true; h.dispatch('change',b); check(picks() === before,'A forced change event on a full phone list adds nothing'); }
  // the sources: About & credits names every one (no label on the pictures)
  { h.scenario('about'); const a = deep(q('.main-card')); check(['via GTA Wiki','via XenoKing','(c) GTABase.com','via six.mics.dev (Mic Scripts)'].every(l=>a.includes(l)),'About & credits names every picture source: GTA Wiki, XenoKing, GTABase, six.mics.dev'); h.scenario('vehicles'); }
  // two ways, one of each model (Test mode: trials open): a car ticked as a garage copy is locked on the phone list, and back
  h.scenario('test_mode');
  check(q('.test-banner') && deep(q('.test-banner')).includes(EN.testModeOn),'Test mode on: the banner on the edit page');
  check(!phone().querySelectorAll('.locked').length && q('[data-nv="chino"]') && q('[data-nv="dodo"]').checked,'Test mode: trials can be picked (Flying Dodo, Chino)');
  check(deep(h.doc.getElementById('review-list')).includes(EN.reviewTest) && deep(h.doc.getElementById('review-list')).includes(EN.reviewTrial),'Review: "Test mode" line, trial picks marked "(trial)"');
  { const g = q('[data-car="car:0:19"]'); g.checked = true; h.dispatch('change',g); }
  check(q('[data-nv="thrax"]').disabled && deep(tile('thrax')).includes('Picked under Garage copies'),'Thrax ticked under Garage copies is locked on the phone list, "Picked under Garage copies"');
  { const b = q('[data-nv="cheetah2"]'); b.checked = true; h.dispatch('change',b); }
  check(q('[data-car="car:0:2"]').disabled && deep(q('#veh-garage')).includes('Picked under Phone list'),'The Cheetah picked on the phone list is locked under Garage copies');
  check(q('#veh-garage').querySelectorAll('image').length === 4 && !q('#veh-garage').querySelector('.pic-credit'),'Garage copies: the four cars with their photos (no labels)');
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
  check(pane('weapons').querySelectorAll('image').length === 6 && !pane('weapons').querySelector('.pic-credit'),'Weapons: 5 pictures, 6 with the kit panel\'s picture (no labels)');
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
  h.click('[data-action="presetWho"][data-who="1"]'); check(deep(q('#pane-presets')).includes('No saved-outfit slot is open for Jason yet'),'Jason: no slot open yet');
  // the main outfit is offered only while the engine's outfitwear row says an outfit this editor put in is worn (value 1)
  h.scenario('edit'); h.click('[data-action="unlockTab"][data-tab="presets"]');
  check(q('#outfit-bar') && !q('#owm-0'),'outfitwear 0: no "Wear the main outfit again"');
  h.dispatch('change',{id:'',dataset:{wearmain:'0'},checked:true});
  check(!deep(h.doc.getElementById('review-list')).includes('Main outfit back on'),'A forced change event cannot wear the main outfit again while the row says 0');
  // Test mode (trials open): five outfits can be picked, the room is 2; a third pick is refused, even by a forced event
  h.scenario('test_mode'); h.click('[data-action="unlockTab"][data-tab="presets"]');
  for (const i of [3,5,6]) { const b = q(`[data-preset="${i}"]`); if (b) { b.checked = true; h.dispatch('change',b); } }
  { const boxes = qa('[data-preset]'), on = boxes.filter(b=>b.checked);
    check(boxes.length === 5 && on.length === 2 && boxes.filter(b=>!b.checked).every(b=>b.disabled),'Test mode: two picks fill the 2 free slots, the other outfits are locked');
    const b = q('[data-preset="6"]'); delete b.attrs.disabled; b.checked = true; h.dispatch('change',b);
    check(qa('[data-preset]').filter(x=>x.checked).length === 2,'A forced third pick past the room is refused'); }
  // ---- Clothing by name: type rows, search, Add all, the 0.3.x pick below first and the new garments from first on
  h.scenario('clothing_names');
  check(qa('.type-row').length > 3 && allIn('ward-chips','.car-chip').length > 3,'Clothing: one row per type, group chips');
  { const s = q('#ward-search'); s.value = 'sneakers'; h.dispatch('input',s); check(qa('.type-row').length === 1 && q('#ward-search') === s,'Search "sneakers": one type row; the box stays'); }
  { const pics = qa('.type-pic'), html = pics.map(p=>deep(p) + ' ' + (p.innerHTML || '')).join(' '); check(pics.length === 1 && /pic\/g\/shoessneakers_fr1_00[1-5]\.webp/.test(h.root.innerHTML || html) , 'Clothing: a type row shows its style picture through picBox (pic/g/<stem>.webp)');
    check(pics.every(p=>p.querySelector('image') && !p.querySelector('.ph')), 'Clothing: no shirt icon under a clothes picture (0.5.1, they are cut-outs)'); }
  h.click('[data-action="wardRowAdd"]');
  { const st = D.create('clothing_names').state, row = n => st.slots[0].items.find(i=>i.kind === 'wardrobe' && i.inv === n), w = D.wardrobe(0, st), sneak = w.filter(x=>x.name === 'Sneakers' && !x.owned).length;
    check(h.root.querySelector(`[data-money="wardrobe:0:0"]`).value === (row(0).value + sneak).toLocaleString('en-US'),'Add all: the wardrobe row counts the picks below first (value + picks)'); }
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
  h.click('[data-action="resetAll"]');
  check(!deep(h.doc.getElementById('review-list')).includes('New clothes') && h.root.querySelector('[data-money="wardrobe:0:0"]').value === '58','Undo all empties every basket, clothing included');
  check(!q('#unlocks-picked') && !qa('[data-ward]').some(b=>b.checked && !b.disabled) && !qa('.type-row').some(r=>cls(r).includes('on')),'Undo all: no piece stays picked');
  h.scenario('weapon_kit'); h.click('[data-action="resetAll"]');
  check(!q('#unlocks-picked') && !qa('[data-gw]').some(b=>b.checked && !b.disabled),'Undo all: the weapon kit picks go too');
  h.scenario('vehicles'); h.click('[data-action="resetAll"]');
  check(!q('#unlocks-picked') && !qa('[data-nv]').some(b=>b.checked && !b.disabled) && room() === 'Room on the phone list: 5 more','Undo all: the phone list picks go too (room 5 again)');
  // ---- Tattoos, About & credits, the Done page, a list that could not be read
  h.scenario('edit');
  check(pane('tattoos').querySelectorAll('.gun-name').map(label).slice(0,3).join('|') === 'Tattoo 1|Tattoo 2|Tattoo 3' && deep(pane('tattoos')).includes('Before 0.4.0 they were called outfits'),'Tattoos: "Tattoo n", and the note that they were called outfits');
  check(q('[data-action="catShow"]') && !q('#veh-grid'),'Before the list is read: "Show the vehicles", no grid (render() reads nothing)');
  h.scenario('about');
  { const t = deep(q('.main-card')); check(['via GTA Wiki','via XenoKing','(c) GTABase.com','github.com/NeonTideVI/neon-tide','OnlyMoisties/gta6-native-db','DurtyFree/gta-vi-data-dumps','Rockstar Games','GPL'].every(s=>t.includes(s)),'About & credits: the three picture labels, Neon Tide, OnlyMoisties, DurtyFree, Rockstar, the GPL'); }
  check(q('#nav-about') && !deep(q('.main-card')).includes('http'),'About: in Tools, plain text only');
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
  real.click('[data-action="unlockTab"][data-tab="vehicles"]'); await flush();
  check(posts.length === 1 && posts[0].url === '/api/catalog' && JSON.stringify(posts[0].body) === JSON.stringify({slot:'sdimg_SAVEDATASARC0001',kind:'vehicles',inv:0}),'A Vehicles tab click posts /api/catalog {slot, kind: vehicles, inv: 0}');
  const realImgs = real.root.querySelectorAll('image').filter(i=>(i.attrs.href || '').startsWith('pic/'));
  check(realImgs.length && realImgs.every(i=>/^pic\/v\/[a-z0-9_]+\.webp\?v=f02b157f$/.test(i.attrs.href)),'Pictures load from the engine: pic/v/<stem>.webp?v=<catalog version>');
  check(!real.root.querySelector('.pic-credit') && !posts.some(p=>p.url === '/api/open_credit'),'Real mode: no source label on the pictures, nothing opens by itself');
  for (const id of ['akane','avarus','alvinov1','buccaneer','pulsebike']) { const b = real.root.querySelector(`[data-nv="${id}"]`); b.checked = true; real.dispatch('change',b); }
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
    await r3.timeouts.pop().fn(); r3.click('[data-action="unlockTab"][data-tab="vehicles"]'); await flush();
    const out = full.mine.find(c=>c.where === 'garage' && c.swap && c.id !== 'avarus'), last = full.mine.find(c=>c.last), g = out.g, Q = sel => r3.root.querySelector(sel), doneOpen = () => { const b = Q('[data-action="rpDone"]'); return !!b && !('disabled' in b.attrs); };
    r3.click('[data-action="vehWay"][data-way="mine"]');
    check(Q('#veh-mine').querySelectorAll('.mine-tile').length === full.mine.length && Q(`[data-action="rpOpen"][data-g="${g}"]`),'Your cars: every car of the save with a picture tile and a Replace button');
    r3.click(`[data-action="rpOpen"][data-g="${g}"]`); await flush();
    check(Q('.rp-pair') && deep(Q('.rp-pair')).includes(out.name) && Q('[data-action="rpDone"]') && !doneOpen(),'Replace dialog: the car going out is shown; Replace waits for the new car');
    r3.dispatch('click', r3.root.querySelectorAll('.rp-pick').find(b=>b.attrs['data-id'] === 'avarus'));
    r3.click('[data-action="rpStep"][data-step="out"]');
    { const b = r3.root.querySelectorAll('.rp-pick').find(x=>x.attrs['data-g'] === last.g); check(b && 'disabled' in b.attrs && /only car out on the street/.test(b.attrs.title || ''),'On a full phone list the only street car cannot go out (the new car is put beside it), and the tile says why'); }
    r3.click('[data-action="rpStep"][data-step="in"]'); r3.dispatch('click', r3.root.querySelectorAll('.rp-pick').find(b=>b.attrs['data-id'] === 'avarus'));
    check(doneOpen() && deep(Q('.rp-pair')).includes('Avarus'),'Replace dialog: with both cars picked, Replace is open');
    r3.click('[data-action="rpDone"]');
    check(!Q('.rp-pair') && Q('#veh-mine').querySelector('.replaced') && deep(Q('#veh-mine').querySelector('.replaced')).includes('Avarus'),'After Replace: the old car is marked, with the new car named');
    r3.click('[data-action="patch"]'); await flush();
    const ch = sent.find(p=>p.url === '/api/patch')?.body.changes.find(c=>c.src === 'phone');
    check(ch && ch.newValue === ch.value && JSON.stringify(ch.pick) === '["avarus"]' && JSON.stringify(ch.swap) === JSON.stringify([g]),'Prepare sends the phone change {pick: [avarus], swap: [the old car guid]}, the count unchanged'); }
  // 2026-12-03: cars put in the hidden pool list: a Move note on the phone list, and Prepare sends the phonefix row
  { const sent = [], st5 = JSON.parse(JSON.stringify(server)), full = D.catalog('vehicles',0,'vehicles',server.policy);
    st5.slots[0].items.push({src:'phonefix',inv:0,idx:0,kind:'phonefix',name:'Added cars: moved into Scooter Bros',value:0,max:1,cars:18});
    const r5 = createHarness(false); await flush();
    r5.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
        return {ok:true,json:async()=>url === '/api/catalog' ? JSON.parse(JSON.stringify(full)) : url === '/api/patch' ? {job:server.job.id} : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(st5))}; };
    await r5.timeouts.pop().fn(); r5.click('[data-action="unlockTab"][data-tab="vehicles"]'); await flush();
    const note = r5.root.querySelector('[data-action="phoneRepair"]');
    check(note && deep(r5.root.querySelector('#veh-phone')).includes('18 cars you added are not in the Scooter Bros app'),'Pool cars: the phone list says 18 added cars are not in Scooter Bros, with a Move button');
    r5.click('[data-action="phoneRepair"]'); r5.click('[data-action="patch"]'); await flush();
    const ch = sent.find(p=>p.url === '/api/patch')?.body.changes.find(c=>c.src === 'phonefix');
    check(ch && ch.value === 0 && ch.newValue === 1,'Pool cars: Prepare sends {src: phonefix, value: 0, newValue: 1}'); }
  // Save Swap (2026-12-03): picking a save shows its cars with pictures, read through /api/swap_cars {id}
  { const sent = [], r4 = createHarness(false); await flush();
    const src = D.swapSources().items[0], cars = D.swapCars(src.id);
    r4.sandbox.fetch = async(url,options = {})=>{ if (options.method === 'POST') { const body = JSON.parse(options.body || '{}'); sent.push({url,body});
        return {ok:true,json:async()=>url === '/api/swap_sources' ? JSON.parse(JSON.stringify(D.swapSources())) : url === '/api/swap_cars' ? JSON.parse(JSON.stringify(cars)) : {}}; }
      return {ok:true,json:async()=>JSON.parse(JSON.stringify(server))}; };
    await r4.timeouts.pop().fn(); r4.click('[data-action="swapLoad"]'); await flush();
    const radio = r4.root.querySelectorAll('input').find(i=>i.attrs['data-swap'] === src.id); radio.checked = true; r4.dispatch('change', radio); await flush(); await flush();
    const box = r4.root.querySelector('.swap-sum'), call = sent.filter(p=>p.url === '/api/swap_cars');
    check(call.length === 1 && JSON.stringify(call[0].body) === JSON.stringify({id:src.id}),'Save Swap: picking a save posts /api/swap_cars {id} once');
    // 2026-12-05, the owner: no car pictures; what the save holds as numbers, grouped (money, cars & garages, Lucia, Jason, progress)
    check(box && deep(box).includes('What this save holds') && box.querySelectorAll('.ss-box').length === 5 && !box.querySelectorAll('.pic-tile').length && deep(box).includes('1,250,000') && deep(box).includes('Lucia') && deep(box).includes('Jason'),'Save Swap: the picked save shows what it holds as numbers in 5 groups, no car pictures'); }
  // a name that is markup shows as text everywhere
  { const evil = JSON.parse(JSON.stringify(vehicles)); evil.items[0].name = '<img src=x onerror=alert(1)>';
    evil.items[1].credit = null; evil.items[2].pic = '../x';   // no credit, no picture; a stem off the route's rule, no picture
    const r2 = createHarness(false); await flush();
    r2.sandbox.fetch = async(url,options = {})=>options.method === 'POST' ? {ok:true,json:async()=>JSON.parse(JSON.stringify(evil))} : {ok:true,json:async()=>JSON.parse(JSON.stringify(server))};
    await r2.timeouts.pop().fn(); r2.click('[data-action="unlockTab"][data-tab="vehicles"]'); await flush();
    check(!r2.root.querySelector('img') && r2.root.innerHTML.includes('&lt;img src=x'),'A catalog name with markup renders escaped');
    const tileOf = id => r2.root.querySelectorAll('.pic-tile').find(t=>t.querySelector(`[data-nv="${id}"]`));
    check(!tileOf('avarus').querySelector('image') && !tileOf('avarus').querySelector('.pic-credit') && deep(tileOf('avarus')).includes(EN.picNone),'A picture without its credit is not drawn ("No picture yet")');
    check(!tileOf('alvinov1').querySelector('image') && !r2.root.querySelectorAll('image').some(i=>(i.attrs.href || '').includes('..')),'A picture stem off the route\'s rule is not drawn'); }
  console.log('PASS: 0.4.0 catalog (Vehicles phone list and Garage copies, credits, trials, room, search, Weapons parts & finish, saved Outfits, Clothing by name, Tattoos, Test mode, About, Done hint, real transport shapes).');
}
