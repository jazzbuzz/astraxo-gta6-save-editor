'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-23 ONE PRESS (the owner: "it's taking time when I press preparing. Sometimes the people think like it's not clicking, they spam it, and then it
// clicks a couple of times, it gives them error"): from the press on Prepare until its task has a page a window says that it works, more presses do
// nothing, an edit that changed meanwhile is asked about again, and on every edit page the engine looks at the edit once the picks rest.
const fs = require('fs'), path = require('path');
module.exports = async function onePrepChecks({createHarness, check}) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 10) => { for (let i = 0; i < n; i++) await flush(); }, J = x => JSON.parse(JSON.stringify(x));
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], deep = e => e ? (e.children?.length ? e.children.map(deep).join(' ') + ' ' + (e.ownText || '') : String(e.textContent || '')) : '';
  { const U = createHarness(true).sandbox.UI_COPY, bad = LANGS.flatMap(l=>['atPreparing', 'prepMaking', 'prepOnce', 'askCancel', 'pcCheckAll'].filter(k=>typeof U[l][k] !== 'string' || !U[l][k].trim() || (l !== 'en' && U[l][k] === U.en[k])).map(k=>l + ':' + k)), css = fs.readFileSync(path.join(__dirname, 'prep-check.css'), 'utf8');
    check(!bad.length && css.includes('.prep-scrim{position:fixed;inset:0') && css.includes('prefers-reduced-motion:reduce){.prep-card'), 'One press: the words of its window in ten languages; it lies over the whole page, and stands still for whoever wants less motion', bad.join(' ')); }

  // a page with the real transport on the edit page; hold.check / hold.make: an answer that waits until let go
  async function rig(more = {}) {
    const r = createHarness(false); await flush();
    const D = r.sandbox.SaveDemo, srv = D.create('edit').state, sent = [], hold = {check:null, make:null}, go = {};
    srv.slots[0].items = [...srv.slots[0].items.filter(i=>i.kind !== 'skill'), ...[0, 1, 2, 3].map(k=>({src:'skill', inv:0, idx:k, kind:'skill', name:'Skill ' + k, value:10, max:100}))];
    const wait = k => hold[k] ? new Promise(ok=>{ go[k] = ok; }) : null;
    r.sandbox.fetch = async (url, o = {}) => {
      if (o.method !== 'POST') return {ok:true, json:async()=>J(srv)};
      const route = url.replace('/api/', ''), body = JSON.parse(o.body || '{}'); sent.push({route, body});
      if (route === 'catalog') return {ok:true, json:async()=>J(D.catalog(body.kind, body.inv, 'edit', srv.policy))};
      let x = {};
      if (route === 'prepare_check') { await wait('check'); x = more.check?.(body) || {ok:true}; }
      if (route === 'patch') { await wait('make'); x = more.make?.(body) || {job:'j-1'}; if (x.job) srv.job = {id:x.job, kind:'patch', status:'running', stage:'patching', error:null}; }
      return x.status ? {ok:false, status:x.status, json:async()=>x.json} : {ok:true, json:async()=>x};
    };
    const poll = async () => { await r.timeouts.pop().fn(); await settle(); };
    await poll(); r.click('[data-action="edCat"][data-cat="character"]'); await settle(4);
    const Q = s => r.root.querySelector(s), T = r.sandbox.UI_COPY.en;
    return {r, srv, sent, hold, go, poll, Q, T, type:(k, v)=>{ const el = Q(`[data-money="skill:0:${k}"]`); el.value = v; r.dispatch('input', el); }, btn:()=>Q('.action-bar [data-action="patch"]'), card:()=>Q('#prep-wait .prep-card'),
      routes:()=>sent.map(x=>x.route).filter(x=>['prepare_check', 'patch'].includes(x)).join(), open:()=>'open' in (Q('#review')?.attrs || {}), last:()=>sent.filter(x=>x.route === 'patch').at(-1)?.body};
  }

  { const t = await rig({}), {T} = t; t.type(0, '40'); t.hold.check = t.hold.make = true;
    const b = t.btn(); t.r.click('.action-bar [data-action="patch"]'); const now = [!!t.card(), b.disabled, deep(b).trim() === T.atPreparing, deep(t.card()).includes(T.pcCheckAll), deep(t.card()).includes(T.prepOnce), !!t.Q('#prep-wait [data-action="prepStop"]')];
    check(now.every(Boolean), 'One press: the very moment Prepare is pressed the window stands ("Checking your changes…", one press is enough, Cancel) and the button says Preparing… and is off', now);
    await settle(); const el = t.btn();
    for (let k = 0; k < 20; k++) { t.r.dispatch('click', Object.assign(Object.create(el), {disabled:false})); await flush(); }      // (as if the button were still on)
    check(t.routes() === 'prepare_check' && t.card() && !t.open(), 'One press: twenty presses more: the engine is asked once, the window stays, the Review stays shut', t.routes());
    t.go.check(); await settle();
    check(t.routes() === 'prepare_check,patch' && deep(t.card()).includes(T.prepMaking) && !t.Q('#prep-wait [data-action="prepStop"]') && t.btn().disabled && deep(t.btn()).trim() === T.atPreparing, 'One press: then "Making your save…", without Cancel; the button still off', deep(t.card()));
    for (let k = 0; k < 20; k++) { const e = t.btn(); if (e) t.r.dispatch('click', Object.assign(Object.create(e), {disabled:false})); await flush(); }
    t.go.make(); await settle();
    check(t.routes() === 'prepare_check,patch' && !t.card() && !t.Q('.action-bar [data-action="patch"]'), 'One press: twenty more while it starts: still one Prepare; then its own page stands and the window is gone', t.routes()); }

  { const t = await rig({}); t.type(0, '40'); t.hold.check = true; t.r.click('.action-bar [data-action="patch"]'); await settle();
    t.r.click('#prep-wait [data-action="prepStop"]'); await settle(); const off = !t.card() && !t.btn().disabled && deep(t.btn()).includes(t.T.generate); t.go.check(); await settle();
    check(off && t.routes() === 'prepare_check' && !t.card() && !t.open() && t.Q('[data-money="skill:0:0"]').value === '40', 'One press: Cancel while the edit is looked at: the window goes, nothing is sent, the change stays', [off, t.routes()]);
    t.hold.check = null; t.r.click('.action-bar [data-action="patch"]'); await settle(); check(t.last()?.changes?.length === 1 && t.routes().endsWith('patch'), '... and Prepare works again', t.routes()); }

  { const t = await rig({check:b=>b.changes.length === 1 ? {ok:false, code:'save_stale_item', detail:'', row:{src:'skill', inv:0, idx:0}} : {ok:true}}); t.type(0, '40'); t.hold.check = true;
    t.r.click('.action-bar [data-action="patch"]'); await settle(); t.type(1, '55'); t.hold.check = null; t.go.check(); await settle(12);
    check(t.routes() === 'prepare_check,prepare_check,patch' && t.last().changes.length === 2 && !t.card(), 'One press: an edit that changed while it was looked at is asked about again and goes (that press was lost before, without a word)', t.routes()); }

  { const t = await rig({check:()=>({ok:false, code:'save_stale_item', detail:'', row:{src:'skill', inv:0, idx:0}})}); t.type(0, '40'); t.r.click('.action-bar [data-action="patch"]'); await settle();
    check(!t.card() && t.routes() === 'prepare_check' && t.open() && t.Q('.rev-bad'), 'One press: a refusal: the window goes and the Review opens at the red row', [t.routes(), t.open()]); }
  { const t = await rig({make:()=>({status:409, json:{error:'busy'}})}); t.type(0, '40'); t.r.click('.action-bar [data-action="patch"]'); await settle();
    check(!t.card() && t.routes() === 'prepare_check,patch' && deep(t.r.root).includes(t.T.errors.busy), 'One press: when the task can\'t start (another one runs), the window goes and the page says why', t.routes()); }

  // the picks rest: the engine looks at the edit by itself, from the page's own clock, once; then Prepare goes on at once
  { const t = await rig({}); await t.poll(); t.type(0, '40'); await t.poll(); const none = t.routes() === ''; t.r.advance(900); await t.poll(); t.type(0, '41'); await t.poll(); t.r.advance(900); await t.poll(); const still = t.routes() === '';
    t.r.advance(700); await t.poll(); const once = t.routes() === 'prepare_check'; t.r.advance(5000); await t.poll(); await t.poll(); const same = t.routes() === 'prepare_check';
    t.r.click('.action-bar [data-action="patch"]'); await settle();
    check(none && still && once && same && t.routes() === 'prepare_check,patch', 'One press: once the picks rest a second and a half the engine looks at the edit by itself, one time; Prepare then asks nothing more', [none, still, once, same, t.routes()]); }
  { const t = await rig({}); await t.poll(); t.r.advance(9000); await t.poll(); await t.poll(); check(t.routes() === '', 'One press: with nothing changed nothing is asked', t.routes()); }

  // a series of presses goes over the page that comes next: a person's press right after another does nothing until there was a pause
  { const t = await rig({}); t.type(0, '40'); t.hold.check = true; const tap = sel => t.r.dispatch('click', t.Q(sel), {isTrusted:true});
    tap('.action-bar [data-action="patch"]'); await settle(); tap('[data-action="edCat"][data-cat="character"]'); t.hold.check = null; t.go.check(); await settle();
    t.srv.job = {id:'j-1', kind:'patch', status:'error', stage:'patching', error:{code:'busy', detail:''}}; await t.poll(); const E = t.Q('[data-action="openView"]'), was = deep(t.r.root), sent = t.sent.length;
    t.r.advance(300); t.r.dispatch('click', E, {isTrusted:true}); await settle(); const kept = deep(t.r.root) === was && t.sent.length === sent;
    t.r.advance(300); t.r.dispatch('click', E, {isTrusted:true}); await settle(); const kept2 = deep(t.r.root) === was; t.r.advance(800); t.r.dispatch('click', E, {isTrusted:true}); await settle();
    check(kept && kept2 && (deep(t.r.root) !== was || t.sent.length > sent), 'One press: the last presses of a series do nothing on the page that came; after a pause its buttons work', [E?.attrs['data-action'], kept, kept2]); }
  console.log('PASS: one press on Prepare: the window at once, extra presses do nothing, Cancel, a changed edit asked again, a refusal, the check while the picks rest.');
};
