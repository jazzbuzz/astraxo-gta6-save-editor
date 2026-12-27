// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-27 Keep it on (Trial, engine/keep_on.py; players: "after playing the vest, the jeans, the face are gone"): the hats and glasses a
// player picks up in the game take the places where the modded pieces have their drawing data. The engine gives the pieces the safest places
// and fills the rows beside them, so none is pushed out.
//   POST /api/keep_on {slot}   how many modded pieces each character has, and how many of them can go (read only)
// app.js gives its helpers (ctx). body(b) puts 'keepOn' into a Prepare that has a look or clothes in it: 'changed' {lucia, jason}, the choice kept
// on this PC for each of the two (on until somebody switches it off), which the engine uses only for whom the Prepare changes; and lucia / jason
// for the one asked for here. note(n): a line on a character's own page, for the save as it is, with "Make
// them stay" (a change of its own: count, review, clear). line(keep, buttons): the same, from the answer of the check before Prepare and on
// the Upload step. And the vest ('vest' of the answer, player_world.py ARMOUR OFF): the game looks after one body armour by itself and puts it on
// in place of a vest no shop sells; "Take body armour out" goes with the Prepare as the Player page's 'player' {armourOff:[...]}.
window.KeepOn = ctx => {
  const {esc, t, tv, icon} = ctx, WHO = ['lucia', 'jason'], KEY = 'axo_keep_on';
  const PARTS = ['npcWear', 'npcDress', 'wearNow', 'parts', 'barber', 'cosmetics', 'tattoos', 'outfitEditor'];   // the parts of a Prepare that put something on
  let on = [true, true], S = {for:'', loading:false, data:null, ask:new Map(), vest:new Set()};
  try { const kept = localStorage.getItem(KEY) || ''; on = on.map((_, n)=>kept[n] !== '0'); } catch { /* on, for this page */ }
  const file = () => ctx.file() || '';
  const trial = () => `<em class="trial-chip">${esc(t('trialTag'))}</em>`;
  const btn = (action, text, n, cls = 'row-btn') => ctx.button(text, action, cls, ctx.blocked(), `data-who="${n}"`);

  async function load() {
    const f = file();
    if (!f || S.loading || S.for === f && S.data) return;
    if (ctx.MOCK) { S = {...S, for:f, data:window.SaveDemo?.keepOn?.() || {characters:[]}}; return; }
    const ask = S = {...S, for:f, loading:true, data:null, ask:S.for === f ? S.ask : new Map(), vest:S.for === f ? S.vest : new Set()};
    await null;
    let data = {characters:[]};
    try { data = await ctx.request('keep_on', {slot:f}); } catch { /* an older engine, a busy one: no line */ }
    if (S !== ask) return;                 // an answer for a save that is not open any more is dropped
    S = {...S, data, loading:false}; ctx.soon();
  }
  const row = n => S.for === file() && (S.data?.characters || []).find(x=>x.inv === n && !x.problem && x.pieces > 0) || null;
  const count = () => file() && S.for === file() ? S.ask.size + S.vest.size : 0;
  function body(b) {
    const looks = PARTS.some(k=>b[k]) || (b.changes || []).some(c=>c.src === 'characters' || c.src === 'playas'), o = {};
    for (const n of [0, 1]) if (count() && S.ask.has(n)) o[WHO[n]] = S.ask.get(n);
    if (looks) o.changed = Object.fromEntries(WHO.map((w, n)=>[w, on[n]]));
    const out = Object.keys(o).length ? {...b, keepOn:o} : b, vests = count() ? [0, 1].filter(n=>S.vest.has(n)).map(n=>WHO[n]) : [];
    return vests.length ? {...out, player:{...(out.player || {}), armourOff:vests}} : out;
  }
  // the save as it is: nothing while a look or clothes for it are picked (the Review says it then)
  function note(n) {
    void load();
    const r = row(n), v = {who:ctx.who[n], n:r?.pieces};
    if (!r) return '';
    return kept(n, r, v) + vest(n, r, v);
  }
  const wrap = (id, ic, text, more, cls = '') => `<p class="ko-note small${cls}" id="${id}" role="note">${icon(ic)}<span>${text}</span>${more}</p>`;
  const vest = (n, r, v) => S.vest.has(n) ? wrap('kov-' + n, 'shield', esc(tv('koVestWill', v)), btn('koVestUndo', t('koUndo'), n), ' ko-will')
    : r.vest ? wrap('kov-' + n, 'alert', `${esc(tv('koVest', v))} ${trial()}`, btn('koVestOff', t('koVestOff'), n), ' ko-open') : '';
  function kept(n, r, v) {
    if (S.ask.has(n)) return wrap('ko-' + n, 'shield', esc(tv(S.ask.get(n) ? 'koWill' : 'koLetWill', v)), btn('koUndo', t('koUndo'), n), ' ko-will');
    if (r.open) return wrap('ko-' + n, 'alert', `${esc(tv('koOpen', {...v, n:r.open}))} ${trial()}`, btn('koMake', t('koMake'), n, 'row-btn primary'), ' ko-open');
    return wrap('ko-' + n, 'shield', esc(tv('koSafe', v)), r.filled ? btn('koLet', t('koLet'), n) : '');
  }
  // what a Prepare does ('keep' of the check's answer and of the save after it): [{who, pieces, on, open, found}]
  function said(keep, buttons) {
    const all = (Array.isArray(keep) ? keep : []).filter(x=>x?.pieces > 0), last = all.filter(x=>x.on).at(-1);      // (what it means for the wheel: said once)
    return all.map(x=>{
      const n = x.who === 'jason' ? 1 : 0, v = {who:ctx.who[n], n:x.pieces};
      return x.on ? `${icon('shield')}<span>${esc(tv('koSafe', v))}${x === last ? ` <small>${esc(t('koTip'))}</small>` : ''} ${trial()}</span>${buttons ? btn('koOff', t('koLet'), n) : ''}`
        : x.open ? `${icon('alert')}<span>${esc(tv('koOpen', {...v, n:x.open}))}</span>${buttons ? btn('koOn', t('koMake'), n) : ''}` : '';
    }).filter(Boolean);
  }
  const line = keep => said(keep).map(x=>`<p class="small ko-note${x.startsWith(icon('alert')) ? ' ko-open' : ''}" role="note">${x}</p>`).join('');
  const li = (n, key) => [n, `<li><span>${esc(tv(key, {who:ctx.who[n]}))} <small>· <span class="trial">${esc(t('reviewTrial'))}</span></small></span></li>`];
  const review = () => !count() ? [] : [0, 1].flatMap(n=>[...(S.ask.has(n) ? [li(n, S.ask.get(n) ? 'koReview' : 'koReviewLet')] : []), ...(S.vest.has(n) ? [[n + ':v', li(n, 'koReviewVest')[1]]] : [])]);
  function click(action, el) {
    if (!/^ko[A-Z]/.test(action)) return false;
    const n = el?.dataset?.who === '1' ? 1 : 0;
    if (action === 'koMake') S.ask.set(n, true);
    else if (action === 'koLet') S.ask.set(n, false);
    else if (action === 'koUndo') S.ask.delete(n);
    else if (action === 'koVestOff') S.vest.add(n);
    else if (action === 'koVestUndo') S.vest.delete(n);
    else if (action === 'koOn' || action === 'koOff') { on[n] = action === 'koOn'; try { localStorage.setItem(KEY, on.map(x=>x ? '1' : '0').join('')); } catch { /* this page only */ } }
    ctx.render();
    return true;
  }
  const clear = () => { S = {for:'', loading:false, data:null, ask:new Map(), vest:new Set()}; };
  return {load, note, line, said, body, count, review, click, clear, drop:(n, vest)=>vest ? S.vest.delete(n) : S.ask.delete(n), get on() { return [...on]; }};
};
