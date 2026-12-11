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
  for (const file of ['i18n.js','locales.js','ps5-paths.js','mock.js','app.js']) new vm.Script(fs.readFileSync(path.join(here,file),'utf8'),{filename:file}).runInContext(context);
  function dispatch(type,target,extra = {}) { assert.ok(target,`Missing ${type} target`); if (target.disabled && type === 'click') return; for (const fn of root.listeners[type] || []) fn({target,preventDefault(){},...extra}); }
  function scenario(id) { const select = doc.getElementById('scenario'); select.value = id; dispatch('change',select); }
  function language(id) { const select = doc.getElementById('language'); select.value = id; dispatch('change',select); }
  const click = selector=>dispatch('click',root.querySelector(selector));
  return {sandbox,root,doc,fetches,intervals,timeouts,dispatch,scenario,language,click,storage,winListeners,advance:ms=>{now += ms;intervals.forEach(t=>t.fn());}};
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
  check(h.root.querySelectorAll('[data-action="edCat"].ecat-tile').map(b=>b.attrs['data-cat']).join(',') === 'money,character,vehicles,weapons,clothing,tattoos,trophies','0.8.5: seven category tiles, in order');
  check(h.doc.getElementById('cat-money').attrs['aria-selected'] === 'true' && shown('money') && ['character','vehicles','weapons','clothing','tattoos','trophies'].every(c=>paneOf(c) && !shown(c)),'0.8.5: Money opens first; the other categories are in the page, hidden');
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
  await friendsChecks();
  console.log('PASS: Share with Friends (own card under Community saves in 10 languages, three options, Your codes and Take back, a send with the two people and the flying save, the code as tiles, Receive: XXXX-XXXX, the save it replaces, Import to PS5 and its steps; no request in the demo; real transport and the job: steps, a wrong code on this page, then the Upload screen with whose save it is).');
  await memberChecks();
  await twinChecks();
  await hideIpChecks();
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
  check(app.includes("const FACES = ['dyln-lucia.webp','dyln-jason.webp'];") && app.includes('const face = n => FACES[n] ? `<span class="who-face" aria-hidden="true">${ptImg(FACES[n])}</span>` : ' + "'';") && ['aria-pressed="${cur === n}">${face(n)}${esc(WHO[n])} <small>','aria-pressed="${armory.who === n}">${face(n)}${esc(WHO[n] ||','data-action="wardWho" data-who="${w}" aria-pressed="${w === n}">${face(w)}${esc(WHO[w])} <small>','data-action="outfitWho" data-who="${w}" aria-pressed="${w === n}">${face(w)}${esc(WHO[w])} <small>','<span class="own-who">${face(n)}${esc(WHO[n])} owns</span>'].every(x=>app.includes(x)),'a small Lucia / Jason face (the dyln paintings, through ptImg) sits next to every Lucia / Jason switch (owner, 2026-12-05)');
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
      check(deep(q('.footer')).includes(SG_LINE + '. Modified version, not the official Save Garage'),`${lang}/${id}: the footer shows the Save Garage line and the modified-version note, in English`);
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
  check(qa('.ecat-tile .ecat-name').map(label).join('|') === 'Money|Character & Skills|Vehicles|Weapons|Clothing & Outfits|Tattoos|Trophies & Map' && qa('.ecat-subtab span').map(label).join('|') === 'Clothing|Outfits','0.8.5 categories in order; Clothing and Outfits share one category, as two tabs');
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
  { const pics = qa('.type-pic'), html = pics.map(p=>deep(p) + ' ' + (p.innerHTML || '')).join(' '); check(pics.length === 1 && /pic\/g\/shoessneakers_fr1_00[1-5]\.webp/.test(h.root.innerHTML || html) , 'Clothing: a type row shows its style picture through picBox (pic/g/<stem>.webp)');
    check(pics.every(p=>p.querySelector('image') && !p.querySelector('.ph')), 'Clothing: no shirt icon under a clothes picture (0.5.1, they are cut-outs)'); }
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
      box.value = 'abc 123'; r7.dispatch('input', box);
      check(box.value === 'ABC 123' && (r7.doc.getElementById('st-plate-show')?.innerHTML || '').replace(/<[^>]*>/g,'') === 'ABC123' && /pl-emb/.test(r7.doc.getElementById('st-plate-show')?.innerHTML || ''),'Typing a plate: capitals, shown on the plate either side of the emblem'); }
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
      check(Q('.nlist') && chips.length === 4 && chips[0].attrs['data-tab'] === 'list' && cls(chips[0]).includes('on') && deep(chips[1]).includes('Wear now') && chips[3].attrs['data-tab'] === 'editor' && deep(chips[3]).includes('Outfit editor'),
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
      r6.click('[data-action="oeCheck"]'); await flush(); await flush();
      const ck = sent.filter(x=>x.url === '/api/outfit_editor_check').at(-1);
      check(ck && JSON.stringify(ck.body.edit) === JSON.stringify({lucia:{slots:{'563e915a':{kits:[['22bb33cc','44e21c90'],['a5ac3cfb','44e21c90']],label:'cbe62f7c'}}}}) && Q('.oe-check')?.attrs.class === 'oe-check ok',
        'Outfit editor: Check posts the edit (nothing written) and says every piece can be written');
      r6.click('[data-action="patch"]'); await flush(); await flush();
      const pb = sent.filter(x=>x.url === '/api/patch').at(-1);
      check(pb && JSON.stringify(pb.body.outfitEditor) === JSON.stringify(ck.body.edit), 'Outfit editor: Prepare changes sends it as outfitEditor, in the same /api/patch'); sent.splice(sent.indexOf(pb), 1);   // the tests below read the first /api/patch
      r6.click('[data-action="oeReset"]'); await flush();
      check(!QA('.oe-slot').some(x=>x.attrs.class.includes('changed')) && !QA('.oe-piece').length, 'Outfit editor: Undo changes puts the place back');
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
    const slots = QA('.nlist-slot');
    check(slots.length === 11 && cls(slots[5]).includes('hidden') && deep(slots[5]).includes('never shows') && deep(slots[3]).includes('Free place (was Soldier)') && cls(slots[0]).includes('used'),
      'The list: 11 slots in the save’s order, the 6th never shown in game, a leftover shown as empty');
    check(Q('#nl-0-0') && Q('#nl-0-0').checked && 'disabled' in Q('#nl-0-0').attrs && Q('.ofx-ps5 .nlist-pick') && deep(Q('.ofx-ps5')).includes('Tested on a PS5') && deep(Q('#pane-presets')).includes('Overnight Charges · bunny pyjamas') && QA('.nlist-pick').filter(x=>!x.querySelector('[data-npick]')?.checked).every(x=>x.querySelector('.trial')) && Q('.ofx-have #nl-0-0'),
      'An outfit already in the list is ticked and fixed (under Already in the wardrobe); Tested on a PS5 group; the game name with its variant; every one to add a Trial');
    { const t = Q('#nl-0-1005'), tile = QA('.nlist-pick').find(x=>x.querySelector('#nl-0-1005'));
      check(t && !t.checked && tile && deep(tile).includes('Workout') && QA('.ofx-ours .nlist-pick').includes(tile) && deep(Q('.ofx-ours')).includes('Our looks') && deep(Q('.ofx-ours')).includes('“Outfit”'),
        '0.6.5: one of our looks is in the game list too, in the Our looks group (saved under the game name “Outfit”), not PS5-tested'); }
    check(!Q('[data-nclear="880274e1"]') && Q('[data-nclear="6d89bedc"]') && deep(slots[2]).includes('Worn now'),'The slot worn now has no Remove box; another outfit in use has one');
    { const b = Q('#nl-0-5'); b.checked = true; r6.dispatch('change',b); }
    check(Q('#nl-0-5').checked && deep(Q('#nlist-bar')).includes('7') && rl().includes('Lucia’s outfit list in the game') && rl().includes('Mall Rats'),'A pick: the bar counts it against the 7 free, Review lists it');
    r6.click('[data-action="presetWho"][data-who="1"]'); await flush();
    r6.click('[data-action="presetTab"][data-tab="list"]');
    { const b = Q('#nl-1-13'); check(b && 'disabled' in b.attrs,'Jason’s list is full: no new outfit until a slot is removed');
      b.checked = true; r6.dispatch('change',b); check(!Q('#nl-1-13').checked,'A forced pick on a full list is refused'); }
    { const c = Q('[data-nclear="563e915a"]'); c.checked = true; r6.dispatch('change',c); }
    check(Q('[data-nclear="563e915a"]').checked && !('disabled' in Q('#nl-1-13').attrs) && rl().includes('Jason’s outfit list: removed'),'Remove on slot 1: Review says so, and one outfit may go in');
    { const b = Q('#nl-1-13'); b.checked = true; r6.dispatch('change',b); }
    { const b = Q('#nl-1-14'); b.checked = true; r6.dispatch('change',b); check(!Q('#nl-1-14').checked,'Only as many new ones as slots removed (the list stays at 10 shown)'); }
    // 2026-12-06: an accepted tick of an outfit with a photo puts it on Jason; the picks go back as they were after
    { const b = Q('#nl-1-13'); b.checked = false; r6.dispatch('change',b); }
    { const b = Q('#nl-1-6'); b.checked = true; r6.dispatch('change',b);
      check(Q('#nl-1-6').checked && deep(Q('.who-stage-name')).trim() === 'SWAT' && /jason_list_swat\.webp/.test(Q('.who-stage-pic image')?.attrs.href || ''),'Ticking SWAT (room made by Remove) puts SWAT on Jason in the big picture');
      const u = Q('#nl-1-6'); u.checked = false; r6.dispatch('change',u); }
    { const b = Q('#nl-1-13'); b.checked = true; r6.dispatch('change',b); check(Q('#nl-1-13').checked && !Q('#nl-1-6').checked,'(picks back: The Cartel Heist)'); }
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
