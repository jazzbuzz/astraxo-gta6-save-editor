'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-22 Fix it for me (the owner: "I don't want errors where people get stuck and they have to come to me"): one registry of
// repairs for everything that stops Prepare or a page. A problem gets ONE main button "Fix it for me" with a small line of what it
// will do; the press does the usual repair itself, says in one line what it did, and keeps an Undo. Interface C7 (CONTRACTS.md):
//   FixIt.add(code, {can(data, h) -> false | true | 'plan line', run(data, h, choice?) -> Promise<{ok, said, undo?}>,
//                    plan?(data, h) -> 'line', choices?(data, h) -> [{label, pic?}] (the user picks one: run gets its number),
//                    action?(data, h) -> {name, data} (a button of the page that already does it, e.g. Download again)})
//   FixIt.can(code, data, h) -> {plan} | null       the first repair of that code that can, and the line of what it will do
//   FixIt.run(code, data, h, choice) -> Promise<{ok, said, undo?}>   (a done repair with undo is kept for its Undo line)
//   FixIt.button(code, data, h) -> html             '' when no repair can (the caller shows its old message then)
//   FixIt.click(action, el) -> true when it was its button (fixIt, fixPick, fixUndo); it calls h.after() itself
//   FixIt.done() -> [{id, said}]  FixIt.undo(id)  FixIt.doneHtml(h)  FixIt.clear()   the Undo lines
// h (the caller's): {t, tv(k, v), esc, after()} and whatever its repairs need. Pages work without window.FixIt (then the old message).
(() => {
  const REG = new Map(), SEEN = new Map(), DONE = [];
  let seq = 0, busy = false;
  const plain = x => String(x ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, 240);
  const esc = (h, v) => (h?.esc ? h.esc(v) : String(v ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])));
  const word = (h, k, v) => { const s = v ? h?.tv?.(k, v) : h?.t?.(k); return typeof s === 'string' && s !== k ? s : ''; };
  function add(code, r) {
    if (!code || !r || typeof r.can !== 'function' || (typeof r.run !== 'function' && typeof r.action !== 'function')) return false;
    if (!REG.has(code)) REG.set(code, []);
    REG.get(code).push(r);
    return true;
  }
  // the repair that can, with its line; a repair that throws can't (a page that is not drawn yet)
  function pick(code, data, h) {
    for (const r of REG.get(code) || []) {
      let ok; try { ok = r.can(data, h); } catch { ok = false; }
      if (!ok) continue;
      let plan = typeof ok === 'string' ? ok : '';
      try { plan = plan || (r.plan ? r.plan(data, h) : ''); } catch { plan = ''; }
      return {r, plan:plain(plan)};
    }
    return null;
  }
  const can = (code, data, h) => { const p = pick(code, data, h); return p ? {plan:p.plan} : null; };
  async function run(code, data, h, choice) {
    const p = pick(code, data, h);
    if (!p || !p.r.run) return {ok:false, said:''};
    let out;
    try { out = await p.r.run(data, h, choice); } catch { out = null; }
    if (!out || !out.ok) return {ok:false, said:plain(out?.said || '')};
    const said = plain(out.said);
    if (typeof out.undo === 'function') DONE.unshift({id:'u' + (++seq), said, undo:out.undo, h});
    if (DONE.length > 12) DONE.length = 12;   // the oldest Undo goes; what was done stays done
    return {ok:true, said, undo:out.undo};
  }
  function remember(code, data, h) {
    const id = 'f' + (++seq);
    SEEN.set(id, {code, data, h});
    if (SEEN.size > 400) SEEN.delete(SEEN.keys().next().value);   // the buttons of old drawings
    return id;
  }
  function button(code, data, h) {
    const p = pick(code, data, h); if (!p) return '';
    const id = remember(code, data, h), go = word(h, 'fxGo'), off = h?.blocked?.() ? ' disabled' : '';
    if (p.r.action) {
      let a = null; try { a = p.r.action(data, h); } catch { a = null; }
      if (!a?.name) return '';
      const at = Object.entries(a.data || {}).map(([k, v])=>` data-${k}="${esc(h, v)}"`).join('');
      return `<span class="fx" data-fx="${id}"><button type="button" class="btn row-btn primary fx-go" data-action="${esc(h, a.name)}"${at}${off}>${esc(h, go)}</button>${p.plan ? `<small class="fx-plan">${esc(h, p.plan)}</small>` : ''}</span>`;
    }
    let list = []; try { list = p.r.choices ? p.r.choices(data, h) || [] : []; } catch { list = []; }
    if (p.r.choices && !list.length) return '';
    const many = list.length ? `<span class="fx-pick" role="group">${list.map((c, k)=>`<button type="button" class="btn row-btn fx-choice" data-action="fixPick" data-fx="${id}" data-c="${k}"${off}>${c.pic ? `<span class="fx-pic">${c.pic}</span>` : ''}<span>${esc(h, c.label)}</span></button>`).join('')}</span>` : '';
    return `<span class="fx" data-fx="${id}">${many ? '' : `<button type="button" class="btn row-btn primary fx-go" data-action="fixIt" data-fx="${id}"${off}>${esc(h, go)}</button>`}${p.plan ? `<small class="fx-plan">${esc(h, p.plan)}</small>` : ''}${many}</span>`;
  }
  async function undo(id) {
    const k = DONE.findIndex(d=>d.id === id); if (k < 0) return false;
    const [d] = DONE.splice(k, 1);
    try { d.undo(); } catch { return false; }
    d.h?.after?.();
    return true;
  }
  function doneHtml(h) {
    return DONE.map(d=>`<li class="fx-done" role="status"><span class="fx-said">${h?.icon ? h.icon('check') : ''}<span>${esc(h, d.said)}</span></span><button type="button" class="btn row-btn fx-undo" data-action="fixUndo" data-fxu="${d.id}">${esc(h, word(h, 'fxUndo'))}</button></li>`).join('');
  }
  // every repair that can, one after the other: list is the problems as they were when Fix all was pressed (an array; a refusal of the
  // engine is about that edit), or a function asked again after each repair
  async function all(list, h, most = 20) {
    const did = [], tried = new Set(), now = () => (typeof list === 'function' ? list() : list) || [];
    for (let k = 0; k < most; k++) {
      const next = now().find(x=>x && !tried.has(x.key || x.code) && pick(x.code, x.data, h) && !pick(x.code, x.data, h).r.choices && !pick(x.code, x.data, h).r.action);
      if (!next) break;
      tried.add(next.key || next.code);
      const r = await run(next.code, next.data, h);
      if (r.ok) { did.push(r); h?.after?.(); }
    }
    if (did.length > 1) {   // one Undo for all of them, the last first
      const ours = did.filter(d=>d.undo), ids = new Set();
      for (const d of DONE.slice(0, ours.length)) ids.add(d.id);
      for (let i = DONE.length - 1; i >= 0; i--) if (ids.has(DONE[i].id)) DONE.splice(i, 1);
      if (ours.length) DONE.unshift({id:'u' + (++seq), said:word(h, 'fxDidAll', {n:did.length}) || did.map(d=>d.said).join(' '), undo:()=>{ for (const d of [...ours].reverse()) d.undo(); }, h});
    }
    return {ok:did.length > 0, n:did.length, said:did.map(d=>d.said)};
  }
  function click(action, el) {
    if (!['fixIt', 'fixPick', 'fixUndo'].includes(action)) return false;
    if (busy) return true;
    if (action === 'fixUndo') { void undo(el?.dataset?.fxu || ''); return true; }
    const s = SEEN.get(el?.dataset?.fx || ''); if (!s) return true;
    if (s.h?.blocked?.()) return true;
    busy = true;
    const choice = action === 'fixPick' ? Number(el.dataset.c) : undefined;
    void run(s.code, s.data, s.h, choice).then(r=>{ busy = false; if (!r.ok && s.h?.failed) s.h.failed(s.code, s.data, r.said); s.h?.after?.(); }, ()=>{ busy = false; s.h?.after?.(); });
    return true;
  }
  // 2026-12-23 two picks of one Prepare that can't be worn together (the engine's fix 'keep', engine/autofix.py): the user keeps one of
  // the two, and the other one leaves the picks the way 'fix:drop' takes a piece out (the page's own repair, with its Undo)
  // (2026-12-23: an entry may name the page's repair that takes it out ('code', e.g. 'fix:unlook' for the hair of Take from this NPC), more of
  // its own picks that leave with it ('also'), and its button's words ('word'))
  const keepDrop = (d, other, piece = other.piece) => ({...d, fix:{do:'drop', part:other.part, who:d.fix.who, piece, name:other.name}});
  const keepCode = other => /^fix:[a-z]+$/.test(other?.code || '') ? other.code : 'fix:drop';
  const keepList = (d, h) => { const L = Array.isArray(d?.fix?.pieces) ? d.fix.pieces.filter(x=>x && /^[0-9a-z_]{1,64}$/.test(x.piece || '')) : [];
    return L.length === 2 && L.every((x, k)=>pick(keepCode(L[1 - k]), keepDrop(d, L[1 - k]), h)) ? L : []; };
  add('fix:keep', {can:(d, h)=>keepList(d, h).length === 2, plan:(d, h)=>word(h, 'fxPlanKeepOne'),
    choices:(d, h)=>keepList(d, h).map(x=>({label:word(h, /^fx[A-Za-z]+$/.test(x.word || '') ? x.word : 'fxKeepIt', {name:plain(x.name || x.piece)}) || plain(x.name || x.piece)})),
    run:async (d, h, c)=>{ const L = keepList(d, h), other = L[1 - c]; if (!L[c] || !other) return {ok:false};
      const dd = keepDrop(d, other), p = pick(keepCode(other), dd, h); if (!p?.r.run) return {ok:false};
      const out = await p.r.run(dd, h); if (!out?.ok) return out || {ok:false};
      const undos = [out.undo];
      for (const id of Array.isArray(other.also) ? other.also : []) { const da = keepDrop(d, other, id), q = pick('fix:drop', da, h), r = q?.r.run ? await q.r.run(da, h) : null; if (r?.ok) undos.push(r.undo); }
      return {...out, undo:()=>{ for (const f of undos.reverse()) f?.(); }}; }});   // one Undo for all of them, the last first (each takes back only its own part)
  // 2026-12-23 a hair colour alone on a look whose own hair takes none (the engine's fix 'hairfirst'): the user picks the hairstyle with it
  // (the page's 'fix:style') or the own look back (the page's 'fix:own'); each is the page's own repair, with its Undo
  const hairWays = (d, h) => [d?.fix?.style ? {code:'fix:style', data:d, label:word(h, 'fxHairStyle', {name:plain(d.fix.name || d.fix.style)})} : null,
    d?.fix?.own ? {code:'fix:own', data:{...d, fix:{do:'own', who:d.fix.who}}, label:word(h, 'fxHairOwn', {who:plain(h?.who?.[d.fix.who === 'jason' ? 1 : 0] || String(d.fix.who).replace(/^./, c=>c.toUpperCase()))})} : null]
    .filter(x=>x && x.label && pick(x.code, x.data, h));
  add('fix:hairfirst', {can:(d, h)=>hairWays(d, h).length > 0, plan:(d, h)=>word(h, 'fxPlanHairFirst'), choices:(d, h)=>hairWays(d, h).map(x=>({label:x.label})),
    run:async (d, h, c)=>{ const x = hairWays(d, h)[c || 0], p = x && pick(x.code, x.data, h); return p?.r.run ? p.r.run(x.data, h) : {ok:false}; }});
  const codes = () => [...REG.keys()];
  window.FixIt = Object.freeze({add, can, run, button, click, undo, done:()=>DONE.map(d=>({id:d.id, said:d.said})), doneHtml, all, codes, clear:()=>{ DONE.length = 0; SEEN.clear(); }, _busy:()=>busy});
})();
