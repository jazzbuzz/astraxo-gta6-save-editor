// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
'use strict';
// Astra XO by JazzBuzz, GPL-3.0. 2026-12-23 (helper EDITAGAIN): after an Upload, "Edit again" (the owner: "It should let me enter again to the
// same save, even if I have 26 changes. Who cares?"), and the texts of Prepare done, Upload and Upload complete ("Why all these texts, man?").
// ui/selftest.cjs calls it with its harness: const editAgainChecks = () => require('./selftest.again.cjs')({createHarness, check, ozServer});
// What is checked: the new words (ten languages, the same {marks}, short); no button asks "Throw them away?" without saying what its yes does
// (a rule over every page file); real transport: after an Upload with the same picks Edit again, the left menu's Edit save and Share codes open
// that save with no question and 0 changes; picks changed after the Prepare: the question, its no, its yes; My saves > Edit, Send and Go back with
// picks: a yes throws them away also when the save opened is the same as before; a Download after the Upload; every other question of the page
// clicked once with no and once with yes; the one short line of a prepared set with its button; the small More of the Upload pages
const fs = require('fs'), path = require('path');
module.exports = async function editAgainChecks({createHarness, check, ozServer}) {
  const read = f => fs.readFileSync(path.join(__dirname, f), 'utf8'), flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 10) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => !el ? '' : (el.textContent || '') + ' ' + el.children.map(deep).join(' '), say = el => deep(el).replace(/\s+/g, ' ').trim(), J = x => JSON.stringify(x);
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], UI = createHarness().sandbox.UI_COPY, EN = UI.en;

  // ---- 1. the words: ten languages, the same {marks}, translated, short
  { const KEYS = ['leaveAfter', 'pwHead', 'pwHeadList', 'pwBody', 'pwBodyUp', 'pwSend', 'sentT', 'sentMore', 'moreSmall', 'doneTwice', 'delWhyMore', 'deleteWhy', 'restoreInfo', 'atDone', 'atAgain'];
    const marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join(), bad = [];
    for (const l of LANGS) for (const k of KEYS) { const s = UI[l][k];
      if (typeof s !== 'string' || !s.trim() || marks(s) !== marks(EN[k]) || (l !== 'en' && s === EN[k])) bad.push(l + ':' + k);
      else if (s.length > (k === 'leaveAfter' ? 120 : 105)) bad.push(l + ':' + k + ' is long (' + s.length + ')'); }
    const line = l => [UI[l].pwHeadList.replace('{list}', ''), UI[l].pwBody.replace('{button}', UI[l].generate)].join(' ').length, long = LANGS.filter(l=>line(l) > 100);
    check(!bad.length && !long.length, 'Edit again: the words of the questions and of the short lines are there in ten languages, translated, with the same {marks}, and short: ' + bad.join(' ') + ' ' + long.map(l=>l + ' ' + line(l)).join()); }

  // ---- 2. every question says what its yes does. The owner's dead button: My saves asked with leaveOk() and gave no "go on" with it
  { const files = fs.readdirSync(__dirname).filter(f=>f.endsWith('.js') && !/\.locales\.js$|^mock/.test(f)), off = [], seen = {};
    const args = (src, i) => { const out = []; let d = 0, from = i, q = ''; for (; i < src.length; i++) { const c = src[i];
      if (q) { if (c === '\\') i++; else if (c === q) q = ''; continue; }
      if (c === "'" || c === '"' || c === '`') { q = c; continue; }
      if ('([{'.includes(c)) d++; else if (')]}'.includes(c)) { if (!d) { out.push(src.slice(from, i)); return out.map(x=>x.trim()).filter(Boolean); } d--; } else if (c === ',' && !d) { out.push(src.slice(from, i)); from = i + 1; } } return out; };
    for (const f of files) { const src = read(f).replace(/^\s*\/\/.*$/gm, '');
      for (const m of src.matchAll(/(\bfunction )?\b(h\.leaveOk|leaveOk|AskBox\.ask|askBox)\(/g)) { if (m[1]) continue; const a = args(src, m.index + m[0].length), kind = m[2];
        if (kind === 'askBox' && !(a[0] || '').startsWith('{')) continue;          // (My saves' and the library list's own boxes in the page: their yes is a button of its own)
        if (kind === 'AskBox.ask' && f === 'app.js') continue;                    // (the window's own definition)
        // 2026-12-24 Custom Build (ui/npc-wardrobe.js Delete: its yes is `gone`): a name counts when that very file makes it a function that runs
        const named = x => /^[A-Za-z_$][\w$]*$/.test(x) && new RegExp(`(?:\\bconst ${x} = (?:async )?(?:\\([^)]*\\)|\\w+) =>|\\bfunction ${x}\\()`).test(src);
        const goes = x => !!x && (/=>/.test(x) || /^(go|yes|again)$/.test(x) || named(x)), go = kind === 'h.leaveOk' ? a[0] : a[1];
        (seen[f] ||= []).push(kind); if (!goes(go)) off.push(f + ': ' + m[0] + a.join(', ').slice(0, 80)); } }
    check(!off.length && (seen['app.js'] || []).length >= 12 && (seen['mysaves.js'] || []).length >= 2, 'Edit again: every question window of every page file gets a function that its yes runs (' + Object.entries(seen).map(([f, v])=>f + ' ' + v.length).join(', ') + '): ' + off.join(' | ')); }

  // a page with the real transport, on the edit page of a save; go(state): the engine's next answer; pick: one switch (counts as a change)
  const VER = 'aabbccddeeff/20261223-100000', NEXT = 'aabbccddeeff/20261223-110000-my';
  const rig = async (more = {}) => { let S = null, job = 40; const asked = [], ans = {yes:true};
    const t = await ozServer('edit', {state:x=>{ S = x; more.state?.(x); }, answer:{patch:()=>({job:++job}), upload:()=>({job:++job}), download:()=>({job:++job}), mysaves_open:()=>({job:++job}), account:()=>({job:++job}), ...more.answer}, more:more.files || []});
    const {r, sent} = t, Q = s=>r.root.querySelector(s), all = s=>r.root.querySelectorAll(s);
    r.sandbox.confirm = m=>{ asked.push(m); return ans.yes; };
    const poll = async () => { await r.timeouts.pop().fn(); await settle(); }, now = async (kind, stage, x = {}) => { Object.assign(S, {job:{...S.job, id:job, kind, status:'done', stage, error:null}}, x); await poll(); };
    const tap = async sel => { const el = Q(sel); if (!el || el.disabled) return el ? 'off' : 'none'; r.click(sel); await settle(); return 'ok'; };
    const on = id => Q(`[data-action="toggleFeature"][data-feature="${id}"]`)?.attrs['aria-pressed'] === 'true', pick = id => tap(`[data-action="toggleFeature"][data-feature="${id}"]`);
    const ids = all('[data-action="toggleFeature"]').filter(b=>!('disabled' in b.attrs) && ['uniquecars', 'stunts', 'waink', 'fishing', 'skills', 'health', 'focus', 'clean'].includes(b.attrs['data-feature'])).map(b=>b.attrs['data-feature']);
    const sel = () => sent.filter(x=>x.route === 'patch').at(-1)?.body.slot || '';
    const say0 = () => say(Q('#change-count')), title = () => say(Q('#screen-title')), open = () => sent.filter(x=>x.route === 'mysaves_open').map(x=>x.body);
    const prepare = async (changes = [{kind:'uniquecars', from:1, to:2}]) => { await tap('[data-action="patch"]'); const s = S.slots.find(x=>x.file === sel()); Object.assign(s, {modified:true, changes, editedAt:1795400000}); await now('patch', 'ready_to_upload', {readyToUpload:true}); return s; };
    const uploaded = async (x = {}) => { ++job; await now('upload', 'uploaded', {readyToUpload:false, uploaded:true, mySavesOpen:VER, ...x}); };
    // the kept save is open again: a new copy, with the same rows as before (the case where the page kept its old picks)
    const opened = async (x = {}, stage = 'ready') => { for (const s of S.slots) Object.assign(s, {modified:false, changes:[]}); await now('mysaves_open', stage, {readyToUpload:false, uploaded:false, mySavesOpen:NEXT, mySaves:{work:true, chain:VER, copy:NEXT, mode:'edit', made:1795400000, saved0:1795400000, check:null, cleared:false, anyway:false, skipped:false, here:true}, ...x}); };
    return Object.assign(t, {Q, all, S:()=>S, asked, ans, poll, now, tap, on, pick, ids, count:say0, title, open, prepare, uploaded, opened, next:()=>++job}); };
  const none = g => g.count() === g.zero, loses = q => q === EN.leaveOne || new RegExp('^' + EN.leaveMany.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace('{n}', '\\d+') + '$').test(q);

  // ---- 3. real transport: Prepare, Upload, Edit again with the same picks: no question, that save, 0 changes
  { const g = await rig(), [a, b] = g.ids; g.zero = g.count();
    await g.pick(a); await g.pick(b); const two = g.on(a) && g.on(b) && g.count() !== g.zero;
    await g.prepare(); const up = g.title() === EN.uploadTitle; await g.uploaded(); const done = g.title() === EN.completeTitle, n = g.asked.length;
    await g.tap('#done-edit'); const sent1 = J(g.open()) === J([{version:VER, mode:'edit'}]) && g.asked.length === n;
    const S = g.S(), was = S.job; S.job = {...was, id:was.id + 1, kind:'mysaves_open', status:'running', stage:'mysaves_copy', error:null}; await g.poll(); const busy = say(g.Q('.steps .step.active .step-name')) === EN.steps[2] && g.title() === EN.stages.mysaves_copy; S.job = was;
    await g.opened(); const edit = g.title() === EN.editTitle, zero = !g.on(a) && !g.on(b) && none(g);
    check(two && up && done && sent1 && busy && edit && zero, 'Edit again (real transport): after a Prepare and its Upload, with the same picks: no question, /api/mysaves_open {version: the one sent, mode: edit}, step 03 of the left menu while it opens, then the edit page of that save with 0 changes, also when its rows are the same as before', {two, up, done, sent1, busy, edit, zero, asked:g.asked, count:g.count(), zero0:g.zero, ids:g.ids}); }

  // ---- 4. picks changed after the Prepare: asked once, in words that are true; no stays, yes opens it with 0 changes
  { const g = await rig(), [a, b] = g.ids; g.zero = g.count();
    await g.pick(a); await g.prepare(); await g.tap('[data-action="editAgain"]'); const back = g.title() === EN.editTitle; await g.pick(b); const more = g.on(a) && g.on(b);
    await g.uploaded(); g.asked.length = 0; g.ans.yes = false; await g.tap('#done-edit');
    const no = g.asked.length === 1 && g.asked[0] === EN.leaveAfter && !g.open().length && g.title() === EN.completeTitle && !g.Q('#ask-box');
    g.ans.yes = true; await g.tap('#done-edit'); const yes = g.asked.length === 2 && J(g.open()) === J([{version:VER, mode:'edit'}]); await g.opened();
    check(back && more && no && yes && g.title() === EN.editTitle && !g.on(a) && !g.on(b) && none(g), 'Edit again (real transport): something changed after the last Prepare: the question says so (no number that counts what was sent), no stays on the page, yes opens the save with 0 changes', {back, more, no, yes, asked:g.asked, count:g.count(), title:g.title()}); }

  // ---- 5. the left menu on Upload complete: Edit save and Share codes were dead there; both open the save just sent
  { const off = [];
    for (const [sel, name] of [['.steps [data-step="2"]', 'Edit save'], ['#nav-share', 'Share codes']]) {
      const g = await rig({files:['share.js']}), a = g.ids[0]; g.zero = g.count(); await g.pick(a); await g.prepare(); await g.uploaded(); g.asked.length = 0;
      const t = await g.tap(sel), asks = g.asked.length, sent1 = J(g.open()) === J([{version:VER, mode:'edit'}]); await g.opened();
      if (!(t === 'ok' && !asks && sent1 && g.title() === EN.editTitle && none(g) && (name !== 'Share codes' || !!g.Q('#cat-share') || / active/.test(g.Q('#nav-share')?.attrs.class || '')))) off.push(name + ' ' + J({t, asks, sent1, title:g.title()}));
    }
    const g = await rig(), a = g.ids[0]; await g.pick(a); await g.prepare(); await g.uploaded({mySavesOpen:null}); await g.tap('.steps [data-step="2"]');
    check(!off.length && g.title() === EN.msEpT && !!g.Q('[data-action="epPs5"]') && !g.open().length, 'Upload complete (real transport): Edit save and Share codes of the left menu open the save just sent (before: nothing happened); with no kept save to open: Edit a save, with its ways', {off, title:g.title()}); }

  // ---- 5c. 2026-12-27 Save to PC (ui/pccopy.js): the changes on the page are prepared first, then the save is read for the PC game, with them;
  // never without them; after a failed Prepare nothing goes on
  { const starts = of => () => { const x = of(), id = x.next(); Object.assign(x.S(), {job:{...x.S().job, id, kind:'patch', status:'running', stage:'patching', error:null}}); return {job:id}; };
    const more = of => ({files:['xbox.locales.js', 'xbox.js', 'pccopy.locales.js', 'pccopy.js'], state:x=>{ x.pcCopy = {supported:true, trial:true, targets:[{path:'C:\\game', runners:['vodka'], lastSaved:1, writable:true, why:null}], open:null, ps5:null, plan:null, running:false}; },
      answer:{patch:starts(of), pccopy:()=>({job:of().next()})}});
    const g = await rig(more(()=>g)), of = route => g.sent.filter(x=>x.route === route), plain = await rig(more(()=>plain));
    await g.pick(g.ids[0]); const n = g.count(), t1 = await g.tap('[data-action="xbPcBarToPc"]'), first = of('patch').length === 1 && !of('pccopy').length, slot = of('patch').at(-1)?.body.slot;
    Object.assign(g.S().slots.find(x=>x.file === slot) || {}, {modified:true, changes:[{kind:'uniquecars', from:1, to:2}], editedAt:1795400000}); await g.now('patch', 'ready_to_upload', {readyToUpload:true});
    const then = J(of('pccopy').map(x=>x.body)) === J([{action:'ps5source', from:'editor'}]) && of('patch').length === 1, editor = g.title() !== EN.uploadTitle;
    await plain.tap('[data-action="xbPcBarToPc"]'); const direct = J(plain.sent.filter(x=>['patch', 'pccopy'].includes(x.route)).map(x=>x.route)) === J(['pccopy']);
    const f = await rig(more(()=>f)); await f.pick(f.ids[0]); await f.tap('[data-action="xbPcBarToPc"]'); Object.assign(f.S(), {job:{...f.S().job, kind:'patch', status:'error', stage:'error', error:{code:'patch_failed'}}}); await f.poll();
    check(t1 === 'ok' && first && then && editor && direct && !f.sent.some(x=>x.route === 'pccopy'), 'Save to PC (real transport): the changes on the page are prepared first, then the save goes on with them; with none it goes on at once; after a failed Prepare nothing goes on', {t1, first, then, editor, direct, n, sent:g.sent.map(x=>x.route).slice(-6)}); }

  // ---- 5b. 2.3.1 Save as a file: its own Prepare, then the copy. The page stays in the editor, at its place, with the picks (it went to the Upload
  // page, "delete the save on your PS5", also for somebody who only wanted a file); Send to PS5 still goes to Upload; a Prepare that failed copies nothing
  { const folder = 'C:\\Saves\\one', starts = of => () => { const x = of(), id = x.next(); Object.assign(x.S(), {job:{...x.S().job, id, kind:'patch', status:'running', stage:'patching', error:null}}); return {job:id}; };   // (as the engine: the task is there at once)
    const words = {files:['npc-wardrobe.locales.js']}, g = await rig({...words, answer:{patch:starts(()=>g), save_as_file:()=>({folder})}}), [a, b] = g.ids, W = g.r.sandbox.window || g.r.sandbox, ys = [];
    await g.pick(a); await g.pick(b); const n = g.count(), of = route => g.sent.filter(x=>x.route === route), was = W.scrollTo; W.scrollY = 640; W.scrollTo = (x, y)=>{ ys.push(y); };
    const t1 = await g.tap('[data-action="saveAsFile"]'), first = of('patch').length === 1 && !of('save_as_file').length, slot = of('patch').at(-1)?.body.slot; W.scrollY = 0; ys.length = 0;      // (the short page of the Prepare: the browser stands at its top)
    Object.assign(g.S().slots.find(x=>x.file === slot) || {}, {modified:true, changes:[{kind:'uniquecars', from:1, to:2}], editedAt:1795400000}); await g.now('patch', 'ready_to_upload', {readyToUpload:true});
    const copy = J(of('save_as_file').map(x=>x.body)) === J([{slot}]), stays = g.title() === EN.editTitle && g.on(a) && g.on(b) && g.count() === n && ys.includes(640), said = say(g.Q('#toasts')).includes(folder); W.scrollTo = was;
    await g.prepare(); const up = g.title() === EN.uploadTitle && of('save_as_file').length === 1;
    const f = await rig({...words, answer:{patch:starts(()=>f), save_as_file:()=>({folder})}}); await f.pick(f.ids[0]); await f.tap('[data-action="saveAsFile"]'); Object.assign(f.S(), {job:{...f.S().job, kind:'patch', status:'error', stage:'error', error:{code:'patch_failed'}}}); await f.poll();
    check(t1 === 'ok' && first && copy && stays && said && up && !f.sent.some(x=>x.route === 'save_as_file'), 'Save as a file (real transport): one Prepare, then one copy of that save; the page stays in the editor at its place with the picks and names the folder; Send to PS5 still goes to Upload; after a failed Prepare nothing is copied', {t1, first, copy, stays, said, up, ys, title:g.title(), count:g.count(), n}); }

  // ---- 6. My saves with picks that are not prepared: Edit, Send and Go back: no stays with the picks, yes opens the save WITHOUT them
  { const off = [], K = {here:VER, open:VER, kept:[{id:VER, here:true, open:true, newest:true, latest:VER, downloaded:1795300000, account:'Player', main:{file:'SARC0001', character:'lucia', progress:50, menuTitle:'Leonida nights', saved:1795300000}, saves:[{file:'SARC0001'}],
      versions:[{id:VER, kind:'download', made:1795300000, edited:false, sent:false, open:true}, {id:NEXT, kind:'edit', made:1795310000, edited:true, sent:true}]}], profiles:[], files:[]};
    for (const [name, sel, body, end] of [['Edit', '[data-action="msEdit"]', {chain:VER, mode:'edit'}, EN.editTitle], ['Send', '[data-action="msSend"]', {chain:VER, mode:'send'}, null], ['Go back', '[data-action="msBack"]', null, EN.editTitle]]) {
      const g = await rig({answer:{mysaves:()=>K}}), a = g.ids[0]; g.zero = g.count(); await g.pick(a); const picked = g.on(a); await g.tap('#nav-mysaves'); await g.poll();
      if (name === 'Go back') await g.tap('[data-action="msVersions"]');
      const there = !!g.Q(sel); g.asked.length = 0; g.ans.yes = false; await g.tap(sel); const no = g.asked.length === 1 && loses(g.asked[0]) && !g.open().length && !!g.Q('#ms-page');
      g.ans.yes = true; await g.tap(sel); const sent1 = g.open(), good = sent1.length === 1 && (!body || J(sent1[0]) === J(body)) && (name !== 'Go back' || typeof sent1[0].version === 'string');
      await (name === 'Send' ? g.opened({readyToUpload:true}, 'ready_to_upload') : g.opened()); const gate = name !== 'Send' || !!g.Q('#ms-gate');
      if (name === 'Send') { if (g.Q('[data-action="msBackEdit"]')) await g.tap('[data-action="msBackEdit"]'); else await g.tap('[data-action="editAgain"]'); }
      if (!(picked && there && no && good && gate && (!end || g.title() === end) && !g.on(a) && none(g))) off.push(name + ' ' + J({picked, there, no, good, sent1, title:g.title(), on:g.on(a), count:g.count()}));
    }
    // Edit on a save file or a profile: the file editor opens that file with 0 changes; it says nothing about an upload (nothing waits for one)
    { const SRC = 'd0000000000000f1', F = {here:null, open:null, kept:[], profiles:[], files:[{id:'f1', source:SRC, user:'Folder: x', label:'Rico 100%', name:'Big Heist', file:'SARC0001', who:'Rico', progress:71.4, kind:'folder', added:1795300000, saved:1795300000}]};
      const g = await rig({answer:{mysaves:()=>F, libedit_open:()=>({job:g.next()})}}), a = g.ids[0], toasts = () => say(g.r.doc.getElementById('toasts')), body = () => g.sent.filter(x=>x.route === 'libedit_open').map(x=>x.body); g.zero = g.count(); await g.pick(a); await g.tap('#nav-mysaves'); await g.poll();
      g.asked.length = 0; g.ans.yes = false; await g.tap('[data-action="msEditFile"]'); const no = g.asked.length === 1 && loses(g.asked[0]) && !body().length && !!g.Q('#ms-page');
      g.ans.yes = true; await g.tap('[data-action="msEditFile"]'); const yes = J(body()) === J([{source:SRC, from:'mysaves'}]);
      const lib = JSON.parse(J(g.S().slots.find(x=>/SARC0001/.test(x.file)))); Object.assign(lib, {file:'LIBRARY', modified:false, changes:[], library:{user:'Folder: x', subtitle:'Big Heist', file:'SARC0001', mysaves:true}}); delete lib.editedAt; await g.now('patch', 'ready', {libedit:lib});
      if (!(no && yes && g.title() === EN.msLeT && !g.on(a) && !/ready to upload/i.test(toasts()))) off.push('Edit a file ' + J({no, yes, asked:g.asked, title:g.title(), on:g.on(a), toasts:toasts()})); }
    check(!off.length, 'My saves (real transport), a pick not prepared: Edit (a kept save, a save file), Send to my PS5 and Go back ask; no stays with the pick; yes opens the save and the pick is gone, also when that save is the same as the one before (it stayed on the page before): ' + off.join(' | ')); }

  // ---- 7. a Download after the Upload: what went up is in that save, so its picks go too; nothing asked
  { const g = await rig(), a = g.ids[0]; g.zero = g.count(); await g.pick(a); await g.prepare(); await g.uploaded(); g.asked.length = 0; await g.tap('#done-dl');
    const down = g.sent.some(x=>x.route === 'download'), n = g.asked.length; for (const s of g.S().slots) Object.assign(s, {modified:false, changes:[]}); await g.now('download', 'ready', {uploaded:false, mySavesOpen:NEXT});
    check(down && !n && g.title() === EN.editTitle && !g.on(a) && none(g), 'Upload complete (real transport): Download from the PS5 again: no question, and the new save shows 0 changes (the picks that went up are in it)', {down, n, title:g.title(), on:g.on(a), count:g.count()}); }

  // ---- 8. another task ran after the Upload (Keep as profile, a folder): one line on top and the bar both offer Edit again; the sent picks are no reason to ask
  { const later = async () => { const g = await rig(), a = g.ids[0]; await g.pick(a); await g.prepare(); await g.uploaded(); g.next(); await g.now('mysaves_keep', 'done', {}); g.asked.length = 0; return g; };
    let dlOk = false; { const g = await later(); await g.tap('#cm-getbox [data-action="cmDownload"]'); const none = !g.asked.length && g.sent.some(x=>x.route === 'download');      // its Download: nothing is lost, so no question ...
      const b = await later(), id = b.ids[1]; await b.pick(id); b.ans.yes = false; await b.tap('#cm-getbox [data-action="cmDownload"]'); const asks = b.asked.length === 1 && b.asked[0] === EN.askDlText && !b.sent.some(x=>x.route === 'download') && b.on(id);
      b.ans.yes = true; await b.tap('#cm-getbox [data-action="cmDownload"]'); dlOk = none && asks && b.asked.length === 2 && b.sent.some(x=>x.route === 'download'); }      // ... and one more pick: it asks, no keeps it, yes downloads
    const g = await later();
    const box = g.Q('#cm-getbox'), bar = g.Q('#bar-why'), again = box?.querySelector('#done-edit'), dl = box?.querySelector('[data-action="cmDownload"]'), two = g.all('#picks-warn').length + g.all('#picks-warn-review').length;
    const text = say(box).includes(EN.sentT) && say(box).includes(EN.msDoneLine) && !!dl, barSays = say(bar); await g.tap('#cm-getbox #done-edit');
    check(g.title() === EN.editTitle && !!again && text && !two && /Edit again/.test(barSays) && !g.asked.length && J(g.open()) === J([{version:VER, mode:'edit'}]) && dlOk, 'After an Upload and another task (real transport): the edit page says once that the save is on the PS5, with Edit again (no download) beside the download, and the bar offers it too; no question about picks that went up, by Edit again or by the download; one more pick: the download asks, no keeps it, yes downloads', {title:g.title(), again:!!again, text, two, barSays, dlOk, asked:g.asked, open:g.open()}); }

  // ---- 9. every other question of the page: no changes nothing, yes does it (another save, another PS5 user in the list, the menu and the console card, a Download, History, a preload)
  { const off = [], h = createHarness(), Q = s=>h.root.querySelector(s), asked = []; let yes = false; h.sandbox.confirm = m=>{ asked.push(m); return yes; };
    const feat = id => Q(`[data-action="toggleFeature"][data-feature="${id}"]`)?.attrs['aria-pressed'] === 'true';
    const start = () => { h.scenario('edit'); if (!feat('uniquecars')) h.click('[data-action="toggleFeature"][data-feature="uniquecars"]'); asked.length = 0; };
    // another save, another PS5 user: the two lists of the edit page, and the accounts page. (The demo opens the edit page anew for another user.)
    for (const [act, dd] of [['pickSlot', 'save'], ['pickAccount', 'account'], ['switchTo', '']]) { start(); const page = () => { if (!dd) { if (Q('#switch-account-top')) h.click('#switch-account-top'); } else if (!Q(`[data-action="${act}"]`)) h.click(`[data-action="ddToggle"][data-dd="${dd}"]`); };
      page(); const now = dd ? Q('#dd-' + dd)?.attrs['data-value'] : '', b = h.root.querySelectorAll(`[data-action="${act}"]`).find(x=>!('disabled' in x.attrs) && (!dd || x.attrs['data-value'] !== now)); if (!b) { off.push(act + ': no other one in the demo'); continue; }
      const key = act === 'switchTo' ? `[data-entry="${b.attrs['data-entry']}"]` : `[data-value="${b.attrs['data-value']}"]`, there = () => !dd || Q('#dd-' + dd)?.attrs['data-value'] === now;
      yes = false; h.click(`[data-action="${act}"]${key}`); if (!dd && Q('[data-action="closeView"]')) h.click('[data-action="closeView"]'); const stays = asked.length === 1 && loses(asked[0]) && there() && feat('uniquecars');
      yes = true; page(); h.click(`[data-action="${act}"]${key}`); await settle();
      if (!(stays && asked.length === 2 && !feat('uniquecars') && (act !== 'pickSlot' || Q('#dd-save')?.attrs['data-value'] === b.attrs['data-value']))) off.push(act + ' ' + J({stays, asked, on:feat('uniquecars'), now, to:b.attrs['data-value'] || b.attrs['data-entry'], is:Q('#dd-' + dd)?.attrs['data-value']})); }
    // History: Clear history, Cancel, then Yes, clear
    h.scenario('edit'); h.click('[data-action="openView"][data-view="history"]'); await settle();
    if (Q('[data-action="histClear"]')) { h.click('[data-action="histClear"]'); const box = !!Q('[data-action="histClearYes"]'); h.click('[data-action="histCancel"]'); const kept = !!Q('[data-action="histClear"]') && !Q('[data-action="histClearYes"]'); h.click('[data-action="histClear"]'); h.click('[data-action="histClearYes"]'); await settle(); if (!(box && kept && !Q('[data-action="histClear"]'))) off.push('histClear'); } else off.push('no history in the demo');
    // a preload: x, then x again
    h.scenario('edit'); if (!Q('[data-action="preloadNew"]')) h.click('[data-cat="money"]');
    if (Q('[data-action="preloadNew"]')) { if (!feat('uniquecars')) h.click('[data-action="toggleFeature"][data-feature="uniquecars"]'); h.click('[data-action="preloadNew"]'); const i = h.doc.getElementById('preload-name'); if (i) i.value = 'Mine'; h.click('[data-action="preloadSave"]');
      const n = h.root.querySelectorAll('[data-action="preloadDel"]').length; h.click('[data-action="preloadDel"]'); const one = h.root.querySelectorAll('[data-action="preloadDel"]').length; h.click('[data-action="preloadDel"]'); if (!(n >= 1 && one === n && h.root.querySelectorAll('[data-action="preloadDel"]').length === n - 1)) off.push('preloadDel ' + J([n, one])); }
    // Xbox: Download while a prepared set waits: no leaves the page and the set, yes downloads and opens the saves
    { const x = createHarness(true, new Map(), false, '&xbox=1', false, [], ['xbox.locales.js', 'xbox.js']), X = s=>x.root.querySelector(s), q = []; let go = false; x.sandbox.confirm = m=>{ q.push(m); return go; };
      x.scenario('connect'); x.click('#xb-plat-xbox'); const ack = X('#xb-ack'); ack.checked = true; x.dispatch('change', ack); await settle(2); x.click('[data-action="xbSignin"]'); await settle(2); x.click('[data-action="xbConfirm"]'); await settle(); x.scenario('upload'); await settle(2); x.click('.steps [data-step="1"]'); await settle(2);
      const page = say(X('#screen-title')), there = !!X('[data-action="xbDownload"]'); if (there) x.click('[data-action="xbDownload"]'); await settle(2); const no = q.length === 1 && q[0] === x.sandbox.UI_COPY.en.xbDropAsk && say(X('#screen-title')) === page && !X('#ask-box');
      go = true; if (there) x.click('[data-action="xbDownload"]'); await settle(); const yes = q.length === 2 && !!X('.xb-editline') && say(X('#screen-title')) !== page; if (!(there && no && yes)) off.push('xbDownload ' + J({page, there, no, yes, q, title:say(X('#screen-title'))})); }
    check(!off.length, 'Every other question of the page (demo): its no changes nothing, its yes does it: another save, another PS5 user (two places), Clear history, a preload, the Xbox download over a prepared set: ' + off.join(' | ')); }

  // ---- 10. a set that is prepared already: one short line, one button that sends it, never two notes for the same thing
  { const off = [], g = await rig(), a = g.ids[0]; await g.pick(a); const s = await g.prepare([{kind:'uniquecars', from:1, to:2}]); await g.tap('[data-action="editAgain"]');
    const blue = !!g.Q('.prepared-note') && !g.Q('#picks-warn') && say(g.Q('.prepared-note')).length < 120 && !!g.Q('.prepared-note [data-action="toUpload"]');
    s.items = s.items.map(i=>i.kind === 'cash' ? {...i, value:(Number(i.value) || 0) + 1} : i); await g.poll();       // the save read again: the picks go, the prepared set is still there
    for (const l of LANGS) { g.r.language(l); const T = UI[l], w = g.Q('#picks-warn'), bar = g.Q('#picks-warn-review'), btns = w ? w.querySelectorAll('.btn') : [];
      if (!(w && bar && btns.length === 1 && btns[0].attrs['data-action'] === 'toUpload' && say(btns[0]) === T.pwSend && say(w).length <= 150 && bar.querySelectorAll('[data-action="toUpload"]').length === 1 && !g.Q('.prepared-note'))) off.push(l + ' ' + J([say(w), btns.map(say), !!g.Q('.prepared-note')])); }
    g.r.language('en'); await g.tap('#picks-warn [data-action="toUpload"]');
    check(blue && !off.length && g.title() === EN.uploadTitle, 'A set that is prepared already (real transport, ten languages): one short line with the one button "Send the prepared set", in the page and in the bar, not beside the blue note; the button opens the Upload page', {blue, off, title:g.title()}); }

  // ---- 11. Upload and Upload complete: what is needed in sight, the rest behind one small More (closed), the "two times" line only after a look change
  { const off = [], shown = el => !el ? '' : el.tag === 'details' || el.tagName === 'DETAILS' || (el.attrs?.class || '').includes('more-box') ? '' : (el.textContent || '') + ' ' + el.children.map(shown).join(' ');
    for (const [name, changes, twice, money] of [['look', [{kind:'characters', inv:0, look:'mandy', src:'characters'}], true, false], ['tattoos', [{kind:'tattoos', from:0, to:2}], true, false], ['money', [{kind:'cash', from:1, to:2}], false, true]]) {
      const g = await rig(), a = g.ids[0]; await g.pick(a); await g.prepare(changes);
      for (const l of LANGS) { g.r.language(l); const T = UI[l], m = g.Q('#up-more'), card = g.Q('.main-card .card-body') || g.Q('.main-card');
        if (!(m && !('open' in m.attrs) && say(m).includes(T.gwSync) && say(m).includes(T.delWhyMore) && !!m.querySelector('#up-twice') === twice && g.all('#up-twice').length === (twice ? 1 : 0) && !!g.Q('#deleted') && !shown(card).includes(T.gwSync) && shown(card).includes(T.deleteWhy))) off.push('upload ' + name + '/' + l + ' ' + J([!!m, say(m).slice(0, 80)])); }
      g.r.language('en'); await g.uploaded();
      for (const l of LANGS) { g.r.language(l); const T = UI[l], m = g.Q('#done-more'), tw = g.Q('#done-twice'), card = g.Q('.main-card'), rest = shown(card).replace(/\s+/g, ' ');
        if (!(m && !('open' in m.attrs) && !!tw === twice && (!twice || (say(tw) === T.doneTwice && rest.includes(T.doneTwice))) && say(m).includes(T.gwSync) && say(m).includes(T.restoreInfo.replace('{button}', T.restore)) && say(m).includes(T.completeNote) === money && !rest.includes(T.gwSync) && !rest.includes(T.completeNote)
          && !!g.Q('#done-edit') && !!g.Q('#done-dl') && !!g.Q('.main-card [data-action="restore"]'))) off.push('done ' + name + '/' + l + ' ' + J([!!m, tw && say(tw), say(m).slice(0, 120)])); }
      g.r.language('en'); const sum = g.Q('#done-more'); if (sum) { sum.open = true; sum.attrs.open = ''; await g.poll(); if (!g.Q('#done-more') || !('open' in g.Q('#done-more').attrs || g.Q('#done-more').open)) off.push(name + ': More closed itself'); }
    }
    check(!off.length, 'Upload and Upload complete (real transport, ten languages): the tip about PS Plus, why the old save is deleted and what Restore original does stand behind one small More that starts closed; "Load the save two times in the game" is in sight on Upload complete after a look or a tattoo, and not after money alone: ' + off.slice(0, 4).join(' | ')); }
  console.log('PASS: 2026-12-23 Edit again: opens the save just sent with no question and 0 changes, a yes really throws the picks away, no dead button on Upload complete, every question clicked, the short line of a prepared set, a small More on the Upload pages, 10 languages.');
};
