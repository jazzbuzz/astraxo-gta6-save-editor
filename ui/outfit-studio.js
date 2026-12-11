'use strict';
// 2026-12-10 Outfit studio (Trial; the owner: "something very professional, like a dummy of Lucia and Jason ... mix and
// match items, on the head, on the chest, whatever, or like also full outfit ... save the outfit as preset").
//
// The page part: a stage (ui/outfit-stage.js, or a 3D stage when one is there and works) beside a picker. The data comes
// from POST /api/outfit_studio (engine/outfit_studio.py, read only). Nothing here decides what may be written: "Save as
// preset" asks the Outfit editor's own check (POST /api/outfit_editor_check) and, when it passes, puts the look into the
// Outfit editor's basket (basket.oedit), so Prepare changes writes it as 'outfitEditor' like any Outfit editor change.
// "Wear it now" uses the existing single-piece path (basket.pieces, the Clothing tab's "Wear it now").
//
// app.js hands in a host object (studioHost there) and calls zone(h), action(name, el, h), input(el, h), change(el, h)
// and after(root, h). No timers, no network of its own, no pictures but the page's picBox.
(() => {
  const PAGE = 30, MAX_LOOK = 60;
  const BRA = '3edc3c10', TOP = '025dd593';       // Lucia never wears a bra with a top in 145 game-written outfits (data)
  const KIND_ORDER = ['worn', 'saved', 'game', 'preset'];
  const S = {open:false, n:0, tab:'top', sub:'', q:'', owned:false, page:1, data:[null, null], look:[[], []], pick:[new Map(), new Map()],
    from:['', ''], save:null, check:null, msg:null, stage:null, stage3d:null, failed3d:false, idx:[null, null],
    key3d:'', names3d:new Map(), miss3d:[], sim3d:[], thumbs:new Map(), seen3d:null};
  const WHO_KEY = ['lucia', 'jason'];

  // ---- data -------------------------------------------------------------------------------------------------------------
  function dataOf(h, n) { const d = S.data[n]; return d && d.for === h.selected() ? d : null; }
  async function load(h, n, force) {
    const cur = S.data[n], sel = h.selected();
    if (!force && cur && cur.for === sel && (cur.loading || cur.d || cur.error)) return;
    // 2026-12-11 review (page-logic-1): the answer belongs to the save (and the ask) it was asked for: one that comes after
    // the save changed (reset, a newer ask) is dropped, never stored under the save chosen meanwhile
    const mine = S.data[n] = {for:sel, loading:true, d:null, error:''}; S.idx[n] = null;
    await null;   // asked while the page draws: the answer draws after that
    try {
      const d = h.MOCK ? h.demo(n) : await h.request('outfit_studio', {slot:sel, who:n});
      if (S.data[n] !== mine) return;
      S.data[n] = {for:sel, loading:false, d, error:''};
      if (!S.look[n].length) { const w = (d.looks || []).find(l=>l.kind === 'worn'); if (w) { S.look[n] = w.kits.map(([id, state])=>({id, state})); S.from[n] = w.name; } }
    } catch (e) { if (S.data[n] !== mine) return; S.data[n] = {for:sel, loading:false, d:null, error:e?.detail || e?.code || String(e)}; }
    h.render();
  }
  // id -> {m, v} for catalogue pieces, and the look-only pieces (costume pieces) from 'others'
  function index(n) {
    const d = S.data[n]?.d;
    if (!d) return new Map();
    if (S.idx[n] && S.idx[n].d === d) return S.idx[n].map;
    const map = new Map();
    for (const m of d.models || []) for (const v of m.v) map.set(v.id, {m, v});
    S.idx[n] = {d, map};
    return map;
  }
  function info(n, id) {
    const x = index(n).get(id);
    if (x) return {id, name:x.v.name || x.m.name, slot:x.m.slot, place:x.m.place, pic:x.m.pic, code:x.v.code || null, v:x.v, m:x.m};
    const o = S.data[n]?.d?.others?.[id];
    return {id, name:o?.name || `Piece ${id}`, slot:o?.slot || null, place:o?.place || 'extras', pic:null, code:null, v:null, m:null};
  }
  const slotName = (d, slot) => { for (const p of d?.places || []) for (const s of p.slots) if (s.slot === slot) return s.name; return ''; };
  const placeName = (h, d, p) => h.t('ostPlace_' + p) || d?.places?.find(x=>x.id === p)?.name || p;

  // ---- the look ---------------------------------------------------------------------------------------------------------
  function put(h, n, v, m) {
    const look = S.look[n];
    if (v.why) { h.toast(why(h, n, v.why), 'error'); return false; }
    if (look.some(x=>x.id === v.id)) return false;
    const next = look.filter(x=>info(n, x.id).slot !== m.slot);   // one piece per wardrobe slot: the new one swaps the old
    if (next.length >= MAX_LOOK) { h.toast(h.tv('ostTooMany', {n:MAX_LOOK}), 'error'); return false; }
    next.push({id:v.id, state:v.state});
    S.look[n] = next; S.check = null; S.pick[n].set(m.key, v.id);
    return true;
  }
  function why(h, n, code) { return h.tv('ostWhy_' + code, {who:h.who[n]}) === 'ostWhy_' + code ? h.tv('ostWhy_other', {code}) : h.tv('ostWhy_' + code, {who:h.who[n]}); }
  // 2026-12-11 review (save-safety-1): what "Wear it now" may send: a catalogue piece the character owns, or one with no
  // reason against it. Never an unowned story piece, locked piece or hideout watch: the 0.6.5 rule of the "all" buttons
  // (owning one early can stop a mission, or a hideout's watch from counting). One can still be ticked by hand in Clothing.
  const wearable = v => !!v && (v.owned || (!v.why && !v.story && !v.watch));
  // why a piece of the look is left out of "Wear it now": 'story' (a story or locked piece), 'watch' (a hideout watch), 'other'
  function leftOut(v) {
    if (wearable(v)) return '';
    return v && (v.why === 'story_garment' || v.why === 'stall_locked' || (v.story && !v.why)) ? 'story' : v && (v.why === 'hideout_watch' || v.watch) ? 'watch' : 'other';
  }
  // its small tag in the look panel, so the user sees it before pressing (the texts of the picker's own tags)
  function leftTag(h, v) {
    const k = leftOut(v);
    if (!v || !k) return '';
    if (v.why === 'stall_locked') return `<span class="tag warn">${h.icon('lock')}${h.esc(h.t('ostLocked'))}</span>`;
    if (k === 'story') return `<span class="tag story">${h.esc(h.t('ostStory'))}</span>`;
    if (k === 'watch') return `<span class="tag">${h.esc(h.t('ostWatch'))}</span>`;
    return v.why === 'unknown_state' || v.why === 'untested_state' ? `<span class="tag">${h.esc(h.t('ostNotTested'))}</span>` : '';
  }
  // 2026-12-11 review (save-safety-2): a piece "Save as preset" may not hold: a saved outfit gives the character every piece
  // in it, so an unowned story piece, locked piece or hideout watch would come early (the engine refuses these too)
  const barred = v => !!v && !v.owned && !!(v.story || v.watch || v.why === 'story_garment' || v.why === 'stall_locked' || v.why === 'hideout_watch');
  // 2026-12-11 review (save-safety-3): "Wear it now" goes on top of what the character wears now (the single-piece path keeps
  // every worn piece whose body slot no new piece takes). The worn pieces that stay on: those of the 'worn' look that are
  // not in the look and whose slot no piece in 'over' (ids that go on) uses. A piece with no slot always stays.
  function staysOn(n, over) {
    const worn = (S.data[n]?.d?.looks || []).find(l=>l.kind === 'worn'), look = new Set(S.look[n].map(x=>x.id));
    const used = new Set(over.map(id=>info(n, id).slot).filter(Boolean));
    return worn ? worn.kits.map(([id])=>info(n, id)).filter(i=>!look.has(i.id) && !(i.slot && used.has(i.slot))) : [];
  }
  const staysText = (h, list) => list.length ? h.tv('ostStaysOn', {list:list.map(i=>i.name).join(', '), wear:h.t('ostWear'), save:h.t('ostSave')}) : '';
  function warnings(h, n) {
    const look = S.look[n], slots = new Set(look.map(x=>info(n, x.id).slot)), out = [];
    if (n === 0 && slots.has(BRA) && slots.has(TOP)) out.push(h.t('ostWarnBra'));
    const top = S.data[n]?.d?.warnPieces || 11;
    if (look.length > top) out.push(h.tv('ostWarnMany', {n:top}));
    return out;
  }
  // item: the piece's item id (the 3D stage's key); item3d only in the demo data, whose ids are made up
  function stagePieces(n) { return S.look[n].map(x=>{ const i = info(n, x.id); return {item:i.v?.item3d || x.id, code:i.code, slot:i.slot, place:i.place, name:i.name, pic:i.pic, state:x.state}; }); }

  // ---- stage (2026-12-10, the owner: "i want real lucia and jason body"): the real 3D body (ui/stage3d.js, Save Garage's
  // models) is the dummy. Where 3D is not on (not chosen yet, off, offline, failed) the stage's place shows a card with the
  // character's portrait and one button, beside the piece board (ui/outfit-stage.js, no drawn body): the page works
  // without 3D too.
  // THE DEFAULT of the users' build: 'ask' (a big button the first time; one click turns it on for good) or 'on' (on from
  // the start). The owner build is always 'on' (his PC, his wish). A user's own choice (on / off) is kept by stage3d.js.
  const USERS_3D = 'ask';
  const has3d = () => typeof window.Stage3D?.create === 'function';
  function on3d(h) {
    if (!has3d()) return false;
    const c = window.Stage3D.choice?.();
    return c === true || (c == null && (h.owner?.() === true || USERS_3D === 'on'));
  }
  const use3d = h => !S.failed3d && on3d(h);
  const W3 = () => window.Stage3D?.words?.() || {};
  const fill3 = (s, o) => String(s || '').replace(/\{(\w+)\}/g, (m, k)=>k in o ? o[k] : m);
  function stage(h) {
    if (!S.stage && window.OutfitStage) S.stage = window.OutfitStage.create({pic:stem=>h.picBox('g', {pic:stem, credit:'via six.mics.dev (Mic Scripts)'}, '', '', true), esc:h.esc, label:p=>h.t('ostPlace_' + p) || p,
      center:who=>card3d(h, who === 'jason' ? 1 : 0)});
    return S.stage;
  }
  // the card in the stage's place while 3D is not on: portrait, one line, one big button
  function card3d(h, n) {
    const W = W3(), who = h.who[n], failed = S.failed3d && on3d(h);
    const line = !has3d() ? '' : failed ? W.failed : fill3(W.askNote, {who});
    const btn = !has3d() ? '' : `<button type="button" class="btn primary ost-3d-go" data-action="ost3d" data-go="1">${h.esc(failed ? W.retry || 'Try again' : fill3(W.show, {who}))}</button>`;
    return `<div class="ost-3d-card${failed ? ' failed' : ''}"><span class="ost-3d-face">${h.face(n)}</span><span class="ost-fig-who">${h.esc(who)}</span>`
      + (line ? `<small class="ost-3d-line"${failed ? ' role="status"' : ''}>${h.esc(line)}</small>` : '') + btn + `</div>`;
  }
  // with 3D on: a small switch to turn it off again, above the stage
  function bar3d(h) {
    const W = W3();
    return `<div class="ost-3d-bar"><button type="button" class="ost-3d-switch on" data-action="ost3d" data-go="0" aria-pressed="true"><span class="ost-3d-knob" aria-hidden="true"></span><b>${h.esc(W.switchLabel || '3D')}</b></button><em class="trial-chip">${h.esc(h.t('trialTag'))}</em></div>`;
  }
  // 2026-12-11 review (real-data-2): the pieces drawn with a stand-in (the nearest model of their kind, the 'ready' event's
  // similar list) are named beside the missing ones, so a look-alike is not taken for the real piece
  const simWord = () => String(W3().similar || 'similar model');
  function missNote(h) {
    if (!S.miss3d.length && !S.sim3d.length) return '';
    const miss = S.miss3d.length ? fill3(W3().missingList || '{list}', {list:S.miss3d.join(', ')}) : '', w = simWord();
    const sim = S.sim3d.length ? `${w.charAt(0).toUpperCase() + w.slice(1)}: ${S.sim3d.join(', ')}` : '';
    return `<p class="muted small ost-3d-miss" id="ost-3d-miss" role="status">${h.icon('info')}<span>${[miss, sim].filter(Boolean).map(h.esc).join('<br>')}</span></p>`;
  }
  // a card picture drawn from a stand-in model gets a small mark (Stage3D.isSimilar, when the 3D stage has it)
  const simMark = (h, who, id) => window.Stage3D?.isSimilar?.(who, id) === true ? `<span class="ost-card-sim">${h.esc(simWord())}</span>` : '';
  function stageHtml(h, n) {
    if (use3d(h)) return `${bar3d(h)}<div class="ost-stage-host" id="ost-stage-host" data-who="${WHO_KEY[n]}"></div>${missNote(h)}`;
    const st = stage(h);
    if (!st) return '';
    st.setLook(WHO_KEY[n], stagePieces(n)); st.setFocus(S.tab === 'looks' ? '' : S.tab);
    return st.html();
  }
  function drop3d() {
    try { S.stage3d?.dispose?.(); } catch { /* gone */ }
    S.stage3d = null; S.el3d = null; S.key3d = ''; S.miss3d = []; S.sim3d = [];
    stopThumbs(true);
  }
  // the card pictures still waiting go (another tab, a search, paging, Lucia/Jason, closing); close also frees the
  // hidden picture viewer (its WebGL context)
  function stopThumbs(close) {
    S.seen3d?.disconnect?.(); S.seen3d = null;
    for (const [k, v] of S.thumbs) if (v === '') S.thumbs.delete(k);
    try { if (close) window.Stage3D?.thumbClose?.(); else window.Stage3D?.thumbCancel?.(); } catch { /* gone */ }
  }
  // after the page drew: a 3D stage lives in one element of its own, moved into the new host each time; the look is
  // sent again only when it changed (a page redraw is not a new look)
  function after(root, h) {
    if (!S.open || !use3d(h)) return;
    const host = root?.querySelector?.('#ost-stage-host');
    if (!host) return;
    try {
      if (!S.stage3d) {
        if (window.Stage3D.choice?.() == null) window.Stage3D.setEnabled(true);   // on by default here: kept like a click
        S.stage3d = window.Stage3D.create({tier:'face'});
        S.stage3d.on?.('failed', ()=>{ S.failed3d = true; drop3d(); h.render(); });
        S.stage3d.on?.('ready', d=>{
          S.miss3d = (d?.missing || []).map(m=>S.names3d.get(m.item) || String(m.item));
          S.sim3d = (d?.similar || []).map(item=>S.names3d.get(item) || String(item));   // 2026-12-11 review (real-data-2)
          const el = h.find('#ost-3d-miss'), html = missNote(h);
          if (el) { if (html) el.outerHTML = html; else el.remove(); } else if (html) h.find('#ost-stage-host')?.insertAdjacentHTML?.('afterend', html);
        });
        S.el3d = document.createElement('div'); S.el3d.className = 'ost-3d'; S.stage3d.mount(S.el3d);
      }
      if (S.el3d && S.el3d.parentNode !== host) host.appendChild(S.el3d);
      const pieces = stagePieces(S.n), key = WHO_KEY[S.n] + '|' + pieces.map(p=>p.item).join(',');
      if (key !== S.key3d) { S.key3d = key; S.names3d = new Map(pieces.map(p=>[p.item, p.name])); S.stage3d.setLook(WHO_KEY[S.n], pieces); }
    } catch { S.failed3d = true; drop3d(); h.render(); return; }
    thumbs3d(root, h);
  }
  // picker cards without a picture: one drawn from the piece's 3D model, only for cards on screen, one at a time
  // (Stage3D.thumb queues them after an idle moment); kept for this page visit
  function thumbs3d(root, h) {
    if (typeof IntersectionObserver !== 'function' || typeof window.Stage3D.thumb !== 'function') return;
    S.seen3d?.disconnect();
    const who = WHO_KEY[S.n];
    S.seen3d = new IntersectionObserver(list=>{
      for (const e of list) {
        if (!e.isIntersecting) continue;
        const ph = e.target, id = ph.dataset.t3, k = who + ':' + id;
        S.seen3d.unobserve(ph);
        if (S.thumbs.has(k)) continue;
        S.thumbs.set(k, '');
        // asked only while its card is still on the page and in view (checked again just before the download starts)
        const alive = ()=>{ if (!ph.isConnected) return false; const b = ph.getBoundingClientRect?.(); return !b || (b.bottom > -120 && b.top < (window.innerHeight || 0) + 120); };
        window.Stage3D.thumb(who, id, 192, {alive}).then(url=>{
          S.thumbs.set(k, url);
          if (ph.isConnected && use3d(h)) ph.outerHTML = window.Stage3D.thumbImg(url, 'ost-card-3d') + simMark(h, who, id);
        }, e=>{ if (e?.code === 'none' || e?.code === 'bad') S.thumbs.set(k, 'x'); else S.thumbs.delete(k); });   // no model: the icon stays, never asked again
      }
    }, {rootMargin:'120px'});
    for (const ph of root.querySelectorAll('.ost-card-ph[data-t3]')) S.seen3d.observe(ph);
  }

  // ---- markup -----------------------------------------------------------------------------------------------------------
  const COLOURS = {black:'#16141c', white:'#f4f1ea', ivory:'#efe6cf', cream:'#eadfc4', red:'#d23a3a', cherry:'#b3122e', burgundy:'#6d1a2c', pink:'#ff7eb6', rose:'#e88aa0',
    orange:'#ff8a3d', yellow:'#ffd23f', gold:'#d9a93a', amber:'#e0a03a', green:'#3c9a5b', olive:'#6f7a3a', khaki:'#b9a86f', teal:'#1f9aa0', blue:'#3a6fd8', navy:'#1f2c57',
    indigo:'#33407a', denim:'#4a6a9a', purple:'#7d4bc4', violet:'#8a62d9', lilac:'#c3a6e6', gray:'#8b8b95', grey:'#8b8b95', silver:'#c9ccd3', charcoal:'#3a3a42',
    brown:'#6f4a2f', tan:'#c19a6b', camel:'#c19a6b', beige:'#d8c3a0', taupe:'#8e7f6f', sand:'#d6c29a', mint:'#9fe0c2', camo:'#6b6b45', platinum:'#e5e4e2', clear:'#dfe7ee'};
  function toneColour(tone) {
    const words = String(tone || '').toLowerCase().match(/[a-z]+/g) || [];
    const c = words.map(w=>COLOURS[w]).filter(Boolean);
    if (c.length >= 2 && c[0] !== c[1]) return `linear-gradient(135deg,${c[0]} 0 50%,${c[1]} 50% 100%)`;
    if (c.length) return c[0];
    let x = 0; for (const ch of String(tone || '?')) x = (x * 31 + ch.charCodeAt(0)) % 360;
    return `hsl(${x} 55% 52%)`;
  }
  function marks(h, v, inLook) {
    if (!v) return '';
    return (inLook ? `<span class="tag swap">${h.esc(h.t('ostOn'))}</span>` : '')
      + (v.worn ? `<span class="tag wearing">${h.esc(h.t('ostWorn'))}</span>` : v.owned ? `<span class="tag ok">${h.esc(h.t('ostOwned'))}</span>` : '')
      + (v.why === 'stall_locked' ? `<span class="tag warn">${h.icon('lock')}${h.esc(h.t('ostLocked'))}</span>` : v.story && !v.owned ? `<span class="tag story">${h.esc(h.t('ostStory'))}</span>`
        : v.watch && !v.owned ? `<span class="tag">${h.esc(h.t('ostWatch'))}</span>` : '')   // 2026-12-11 review (save-safety-2): the Clothing tab's Hideout watch tag
      + (v.why === 'unknown_state' || v.why === 'untested_state' ? `<span class="tag">${h.esc(h.t('ostNotTested'))}</span>` : '')
      + (v.trial ? `<span class="tag trial">${h.esc(h.t('trialTag'))}</span>` : '');
  }
  function card(h, n, m, inLook) {
    const lookV = m.v.find(v=>inLook.has(v.id)), want = S.pick[n].get(m.key);
    const cur = lookV || m.v.find(v=>v.id === want) || m.v.find(v=>!v.why) || m.v[0], off = m.v.every(v=>v.why), blocked = h.blocked();
    const sw = m.v.length > 1 ? `<div class="ost-sw" role="group" aria-label="${h.esc(h.tv('ostColours', {n:m.v.length}))}">${m.v.slice(0, 9).map(v=>`<button type="button" class="ost-swatch${v.id === cur.id ? ' on' : ''}${v.why ? ' off' : ''}${inLook.has(v.id) ? ' worn' : ''}" style="--sw:${toneColour(v.tone)}" data-action="ostPut" data-key="${h.esc(m.key)}" data-id="${h.esc(v.id)}" title="${h.esc(v.tone || v.name)}" aria-label="${h.esc(v.name)}" ${blocked ? 'disabled' : ''}></button>`).join('')}${m.v.length > 9 ? `<span class="ost-sw-more">+${m.v.length - 9}</span>` : ''}</div>` : '';
    const id3 = cur.item3d || cur.id, t3 = !m.pic && use3d(h) ? S.thumbs.get(WHO_KEY[n] + ':' + id3) : undefined;   // a picture from the 3D model
    const picture = m.pic ? h.picBox('g', {pic:m.pic, credit:'via six.mics.dev (Mic Scripts)'}, '', '', true)
      : t3 && t3 !== 'x' ? window.Stage3D.thumbImg(t3, 'ost-card-3d') + simMark(h, WHO_KEY[n], id3)
      : `<span class="ost-card-ph" aria-hidden="true"${use3d(h) && t3 === undefined ? ` data-t3="${h.esc(id3)}"` : ''}>${h.icon('hanger')}</span>`;
    return `<div class="ost-card${lookV ? ' on' : ''}${off ? ' off' : ''}"><button type="button" class="ost-card-main" data-action="ostPut" data-key="${h.esc(m.key)}" data-id="${h.esc(cur.id)}" aria-pressed="${!!lookV}" ${blocked ? 'disabled' : ''}${cur.why ? ` title="${h.esc(why(h, n, cur.why))}"` : ''}>`
      + `<span class="ost-card-pic">${picture}<span class="ost-card-marks">${marks(h, cur, !!lookV)}</span>${lookV ? `<span class="ost-card-check" aria-hidden="true">${h.icon('check')}</span>` : ''}</span>`
      + `<span class="ost-card-text"><b>${h.esc(m.name)}</b><small>${h.esc([cur.tone, slotName(S.data[n].d, m.slot)].filter(Boolean).join(' · '))}</small></span></button>${sw}</div>`;
  }
  function lookCard(h, n, l) {
    const pics = l.kits.map(([id])=>info(n, id)).filter(x=>x.pic).slice(0, 4);
    const mosaic = `<span class="ost-mosaic n${Math.max(1, pics.length)}">${pics.length ? pics.map(x=>`<span>${h.picBox('g', {pic:x.pic, credit:'via six.mics.dev (Mic Scripts)'}, '', '', true)}</span>`).join('') : `<span class="ost-card-ph">${h.icon('hanger')}</span>`}</span>`;
    const on = S.from[n] === l.name && S.look[n].length === l.kits.length && l.kits.every(([id])=>S.look[n].some(x=>x.id === id));
    return `<button type="button" class="ost-lookcard${on ? ' on' : ''}" data-action="ostLook" data-id="${h.esc(l.id)}" ${h.blocked() ? 'disabled' : ''}>${mosaic}<span class="ost-card-text"><b>${h.esc(l.name)}</b><small>${h.esc(h.tv('ostPieces', {n:l.kits.length}))}</small></span><span class="ost-try">${h.esc(on ? h.t('ostOnNow') : h.t('ostTryOn'))}</span></button>`;
  }
  function picker(h, n, d) {
    const inLook = new Set(S.look[n].map(x=>x.id)), models = d.models || [];
    // Full outfits first (2026-12-10: at the far end of a scrolling row it was easy to miss)
    const tabs = [{id:'looks', name:h.t('ostFull'), n:(d.looks || []).length}, ...d.places.filter(p=>models.some(m=>m.place === p.id)).map(p=>({id:p.id, name:h.t('ostPlace_' + p.id) || p.name, n:models.filter(m=>m.place === p.id).length}))];
    if (!tabs.some(x=>x.id === S.tab)) S.tab = tabs[1]?.id || 'looks';
    const chips = `<div class="ost-tabs" role="tablist" aria-label="${h.esc(h.t('ostPlaces'))}">${tabs.map(x=>`<button type="button" role="tab" class="ost-tab${x.id === S.tab ? ' on' : ''}${x.id === 'looks' ? ' looks' : ''}" data-action="ostTab" data-tab="${x.id}" aria-selected="${x.id === S.tab}"><span>${h.esc(x.name)}</span><small>${x.n}</small></button>`).join('')}</div>`;
    if (S.tab === 'looks') {
      const groups = KIND_ORDER.map(k=>[k, (d.looks || []).filter(l=>l.kind === k)]).filter(([, list])=>list.length);
      const body = groups.map(([k, list])=>`<div class="ost-lookgroup"><h5>${h.esc(h.tv('ostKind_' + k, {who:h.who[n]}))} <small>${list.length}</small></h5><div class="ost-lookgrid">${list.map(l=>lookCard(h, n, l)).join('')}</div></div>`).join('');
      return `${chips}<p class="muted small ost-hint">${h.esc(h.t('ostLooksHint'))}</p>${body || `<p class="ost-none">${h.esc(h.t('ostNone'))}</p>`}`;
    }
    const place = d.places.find(p=>p.id === S.tab), here = models.filter(m=>m.place === S.tab);
    const subs = (place?.slots || []).filter(s=>here.some(m=>m.slot === s.slot));
    if (S.sub && !subs.some(s=>s.slot === S.sub)) S.sub = '';
    const q = S.q.trim().toLowerCase();
    const shown = here.filter(m=>(!S.sub || m.slot === S.sub) && (!S.owned || m.v.some(v=>v.owned)) && (!q || m.name.toLowerCase().includes(q) || m.v.some(v=>(v.tone || '').toLowerCase().includes(q))))
      .sort((a, b)=>(b.v.some(v=>inLook.has(v.id)) - a.v.some(v=>inLook.has(v.id))) || (a.v.every(v=>v.why) - b.v.every(v=>v.why)) || (b.v.some(v=>v.owned) - a.v.some(v=>v.owned)) || (!!b.pic - !!a.pic) || a.name.localeCompare(b.name));
    const subChips = subs.length > 1 ? `<div class="cat-chips ost-subs" role="group" aria-label="${h.esc(h.t('ostLayers'))}"><button type="button" class="car-chip${S.sub ? '' : ' on'}" data-action="ostSub" data-slot="" aria-pressed="${!S.sub}">${h.esc(h.t('ostAll'))}</button>${subs.map(s=>`<button type="button" class="car-chip${S.sub === s.slot ? ' on' : ''}" data-action="ostSub" data-slot="${s.slot}" aria-pressed="${S.sub === s.slot}">${h.esc(s.name)} <small>${here.filter(m=>m.slot === s.slot).length}</small></button>`).join('')}</div>` : '';
    const tools = `<div class="ost-find"><input class="text-input ost-q" id="ost-q" type="search" placeholder="${h.esc(h.t('ostSearch'))}" aria-label="${h.esc(h.t('ostSearch'))}" autocomplete="off" spellcheck="false" value="${h.esc(S.q)}"><button type="button" class="car-chip ost-own${S.owned ? ' on' : ''}" data-action="ostOwned" aria-pressed="${S.owned}">${h.esc(h.t('ostOwnedOnly'))}</button></div>`;
    const count = shown.length, page = shown.slice(0, S.page * PAGE);
    const grid = count ? `<div class="ost-grid">${page.map(m=>card(h, n, m, inLook)).join('')}</div>${count > page.length ? `<div class="ost-more-row">${h.button(h.tv('ostShowMore', {n:count - page.length}), 'ostMore', 'row-btn')}</div>` : ''}`
      : `<div class="ost-none">${h.icon('info')}<b>${h.esc(h.t('ostNoneTitle'))}</b><span>${h.esc(h.t('ostNone'))}</span>${q || S.owned || S.sub ? h.button(h.t('ostReset'), 'ostReset', 'row-btn') : ''}</div>`;
    return `${chips}${tools}${subChips}<p class="muted small ost-count" role="status">${h.esc(h.tv('ostCount', {n:count}))}</p>${grid}`;
  }
  function lookPanel(h, n, d) {
    const look = S.look[n], blocked = h.blocked();
    const order = p => ['head', 'face', 'top', 'under', 'hands', 'legs', 'feet', 'extras'].indexOf(p);
    const rows = look.map(x=>info(n, x.id)).sort((a, b)=>order(a.place) - order(b.place));
    const list = rows.length ? `<ul class="ost-look">${rows.map(x=>`<li class="ost-look-row"><span class="ost-look-pic">${x.pic ? h.picBox('g', {pic:x.pic, credit:'via six.mics.dev (Mic Scripts)'}, '', '', true) : `<span class="ost-noimg">${h.esc((x.name || '?').charAt(0).toUpperCase())}</span>`}</span><span class="ost-look-t"><b>${h.esc(x.name)}</b><small>${h.esc(slotName(d, x.slot) || placeName(h, d, x.place))}</small></span>${leftTag(h, x.v)}<button type="button" class="oe-x ost-x" data-action="ostDel" data-id="${h.esc(x.id)}" aria-label="${h.esc(h.tv('ostRemove', {name:x.name}))}" ${blocked ? 'disabled' : ''}>${h.icon('x')}</button></li>`).join('')}</ul>`
      : `<div class="ost-look-empty">${h.icon('hanger')}<span>${h.esc(h.t('ostEmptyLook'))}</span></div>`;
    const warn = warnings(h, n).map(w=>`<p class="oe-check warn">${h.icon('alert')}<span>${h.esc(w)}</span></p>`).join('');
    const msg = S.msg && S.msg.n === n ? `<p class="oe-check ${S.msg.kind}" role="status">${h.icon(S.msg.kind === 'ok' ? 'check' : 'alert')}<span>${h.esc(S.msg.text)}</span></p>` : '';
    const inBasket = [...h.oedit[n].keys()].length;
    const acts = `<div class="ost-acts">${h.button(h.t('ostSave'), 'ostSaveOpen', 'primary small-btn', blocked || !look.length || !(d.slots || []).length)}${h.canWear(n) ? h.button(h.t('ostWear'), 'ostWear', 'ghost small-btn', blocked || !look.some(x=>wearable(info(n, x.id).v))) : ''}${look.length ? h.button(h.t('ostClear'), 'ostClear', 'ghost small-btn', blocked) : ''}</div>`
      // 2026-12-11 review (save-safety-3): before pressing, which worn pieces Wear it now leaves on (not again under a Wear message)
      + (h.canWear(n) && look.length && !(S.msg && S.msg.n === n && S.msg.wear) ? (t => t ? `<p class="muted small ost-stays">${h.esc(t)}</p>` : '')(staysText(h, staysOn(n, look.filter(x=>wearable(info(n, x.id).v)).map(x=>x.id)))) : '');
    return `<section class="ost-lookbox" aria-label="${h.esc(h.t('ostYourLook'))}"><div class="ost-lookhead"><b>${h.esc(h.t('ostYourLook'))}</b><small>${h.esc(S.from[n] ? h.tv('ostFrom', {name:S.from[n]}) : h.tv('ostPieces', {n:look.length}))}</small>${inBasket ? `<span class="tag swap">${h.esc(h.tv('ostInChanges', {n:inBasket}))}</span>` : ''}</div>${list}${warn}${msg}${acts}${S.save && S.save.n === n ? saveBox(h, n, d) : ''}</section>`;
  }
  function saveBox(h, n, d) {
    const slots = d.slots || [], labels = d.labels || [{hash:d.generic, name:'Outfit'}];
    // 2026-12-11 review (page-logic-3): the studio data is the save as downloaded (Prepare changes always starts from it), so a
    // place that holds a look in the changes (a Save as preset before, also one already prepared) is shown as that look and
    // is never the default pick: a second look would quietly replace it
    const mine = s => h.oedit[n].get(s.slot);
    if (!slots.some(s=>s.slot === S.save.slot)) S.save.slot = (slots.find(s=>s.empty && !mine(s)) || slots.find(s=>!mine(s)) || slots[0])?.slot || '';
    if (!labels.some(l=>l.hash === S.save.label)) S.save.label = labels[0]?.hash || d.generic;
    const optText = s => { const c = mine(s); if (c?.kits?.length) return h.tv('ostSlotMine', {pos:s.pos, name:labels.find(l=>l.hash === c.label)?.name || h.t('ostSavedOutfit'), n:c.kits.length});
      return s.empty || c ? h.tv('ostSlotFree', {pos:s.pos}) : h.tv('ostSlotUsed', {pos:s.pos, name:s.name || h.t('ostSavedOutfit'), n:s.pieces}); };
    const opt = s => `<option value="${s.slot}" ${s.slot === S.save.slot ? 'selected' : ''}>${h.esc(optText(s))}</option>`;
    const busy = !!S.check?.busy;
    return `<div class="ost-save"><h5>${h.icon('hanger')}${h.esc(h.t('ostSaveTitle'))} <em class="trial-chip">${h.esc(h.t('trialTag'))}</em></h5>`
      + `<label class="oe-name"><span>${h.esc(h.t('ostSlot'))}</span><select id="ost-slot" ${busy ? 'disabled' : ''}>${slots.map(opt).join('')}</select></label>`
      + `<label class="oe-name"><span>${h.esc(h.t('ostLabel'))}</span><select id="ost-label" ${busy ? 'disabled' : ''}>${labels.map(l=>`<option value="${l.hash}" ${l.hash === S.save.label ? 'selected' : ''}>${h.esc(l.name)}</option>`).join('')}</select></label>`
      + `<p class="muted small">${h.esc(h.tv('ostSaveNote', {who:h.who[n], button:h.t('generate')}))}</p>`
      // wave 3a: this save is prepared, but the page holds no picks for it (the page's rule, app.js picksWarnOn)
      + ((w => w ? `<p class="ost-picks-warn" role="note">${h.icon('alert')}<span>${h.esc(w)}</span></p>` : '')(h.picksWarn ? h.picksWarn() : ''))
      + `<div class="ost-acts">${h.button(busy ? h.t('ostChecking') : h.t('ostSaveGo'), 'ostSaveGo', 'primary small-btn', busy || h.blocked())}${h.button(h.t('ostCancel'), 'ostSaveCancel', 'ghost small-btn', busy)}</div></div>`;
  }
  function studio(h) {
    if (S.forSave !== h.selected()) { reset(); S.forSave = h.selected(); }
    const n = S.n, d = dataOf(h, n);
    if (!d) void load(h, n);
    const segs = `<div class="segmented ost-who" role="group" aria-label="${h.esc(h.t('whoLabel'))}">${[0, 1].map(w=>`<button type="button" class="seg ${w === n ? 'on' : ''}" data-action="ostWho" data-who="${w}" aria-pressed="${w === n}">${h.face(w)}${h.esc(h.who[w])}${S.look[w].length ? ` <small>${S.look[w].length}</small>` : ''}</button>`).join('')}</div>`;
    const head = `<div class="ost-head"><div class="ost-title"><span class="ost-ico" aria-hidden="true">${h.icon('hanger')}</span><div><b>${h.esc(h.t('ostName'))} <em class="trial-chip">${h.esc(h.t('trialTag'))}</em></b><small>${h.esc(h.tv('ostIntro', {who:h.who[n]}))}</small></div></div>${segs}${h.button(h.t('ostClose'), 'ostClose', 'ghost small-btn ost-close')}</div>`;
    if (!d || d.loading) return `<div class="ost ${n ? 'who-j' : 'who-l'}">${head}<div class="ost-loading" role="status">${h.skeleton(3)}<span class="muted small">${h.esc(h.tv('ostLoading', {who:h.who[n]}))}</span></div></div>`;
    if (d.error) return `<div class="ost ${n ? 'who-j' : 'who-l'}">${head}<p class="inline-error">${h.esc(d.error)}</p>${h.button(h.t('ostRetry'), 'ostRetry', 'row-btn')}</div>`;
    if (d.d.problem) return `<div class="ost ${n ? 'who-j' : 'who-l'}">${head}<p class="inline-error">${h.esc(h.tv('ostProblem', {who:h.who[n]}))}</p></div>`;
    return `<div class="ost ${n ? 'who-j' : 'who-l'}">${head}<div class="ost-body"><div class="ost-left-col">${stageHtml(h, n)}${lookPanel(h, n, d.d)}</div><div class="ost-pick">${picker(h, n, d.d)}</div></div><p class="muted small ost-foot">${h.esc(h.t('ostFoot'))}</p></div>`;
  }
  // the "New features · Trial" group in Clothing & Outfits: a card that opens the studio in place
  function zone(h) {
    if (!window.OutfitStage) return '';
    const card = `<div class="ost-zone-card"><span class="ost-zone-art" aria-hidden="true">${h.icon('hanger')}</span><div class="ost-zone-t"><b>${h.esc(h.t('ostName'))} <em class="trial-chip">${h.esc(h.t('trialTag'))}</em></b><small>${h.esc(h.t('ostZoneSub'))}</small></div>${S.open ? '' : h.button(h.t('ostOpen'), 'ostOpen', 'primary small-btn ost-open', h.blocked())}</div>`;
    return `<section class="veh-more ost-zone" id="ost-zone"><h3 class="veh-h">${h.icon('sparkle')}<span>${h.esc(h.t('ostZoneTitle'))}</span><small>${h.esc(h.t('ostZoneNote'))}</small></h3>${S.open ? studio(h) : card}</section>`;
  }

  // ---- events -----------------------------------------------------------------------------------------------------------
  async function saveGo(h) {
    const n = S.n, d = dataOf(h, n)?.d, look = S.look[n], sv = S.save;
    if (!d || !sv || !sv.slot) return;
    // "Take all off" while the save box is open: say why nothing is saved (the button did nothing before 0.9.3)
    if (!look.length) { S.msg = {n, kind:'bad', text:h.t('ostEmptyLook')}; h.render(); return; }
    const kits = look.map(x=>[x.id, x.state]), edit = {[WHO_KEY[n]]:{slots:{[sv.slot]:{kits, label:sv.label}}}};
    // 2026-12-11 review (save-safety-2): refused here, before the engine is asked, with the pieces named (barred)
    const bar = look.map(x=>info(n, x.id)).filter(i=>barred(i.v));
    if (bar.length) { S.msg = {n, kind:'bad', text:h.tv('ostTakeOff', {list:bar.map(i=>i.name).join(', '), who:h.who[n]})}; h.render(); return; }
    // 2026-12-11 review (page-logic-2): the check is for this save's data; an answer that comes after the save changed (another
    // save, a new revision: the basket is another one now) is dropped, and the user is told
    const sel = h.selected(), mine = S.data[n], ck = S.check = {busy:true}; S.msg = null; h.render();
    const moved = () => h.selected() !== sel || S.data[n] !== mine;
    try {
      const r = h.MOCK ? {problems:{[WHO_KEY[n]]:{[sv.slot]:[]}}} : await h.request('outfit_editor_check', {slot:sel, edit});
      if (moved()) { if (S.check === ck) S.check = null; S.msg = {n, kind:'bad', text:h.t('ostChanged')}; h.render(); return; }
      const probs = r?.problems?.[WHO_KEY[n]]?.[sv.slot];
      if (Array.isArray(probs) && !probs.length) {
        h.oedit[n].set(sv.slot, {kits, label:sv.label}); h.syncPicks();
        S.msg = {n, kind:'ok', text:h.tv('ostSavedMsg', {button:h.t('generate')})}; S.save = null;
      } else {
        const list = Array.isArray(probs) ? [...new Set(probs)].map(c=>h.t('ostProb_' + c) || c.replace(/_/g, ' ')).join(', ') : '';
        S.msg = {n, kind:'bad', text:h.tv('ostCantYet', {what:list || '?'})};
      }
    } catch (e) {
      if (moved()) { if (S.check === ck) S.check = null; S.msg = {n, kind:'bad', text:h.t('ostChanged')}; h.render(); return; }
      let text = String(e?.detail || e?.code || e);
      text = text.replace(/\b([0-9a-f]{8})\b/g, (m, id)=>{ const i = index(n).get(id) || (d.others || {})[id] ? info(n, id) : null; return i ? `${i.name} (${id})` : m; });
      S.msg = {n, kind:'bad', text};
    }
    S.check = null; h.render();
  }
  async function wear(h) {
    // 2026-12-11 review (save-safety-1): only the pieces "Wear it now" may send (wearable); the message says what was left
    // out and why (the page's studioWear leaves out a story piece or hideout watch its Clothing list marks, too)
    const n = S.n, rows = S.look[n].map(x=>info(n, x.id)), ids = rows.filter(i=>wearable(i.v)).map(i=>i.id);
    const left = {story:0, watch:0};
    for (const i of rows) { const k = leftOut(i.v); if (k === 'story' || k === 'watch') left[k]++; }
    S.msg = null;
    try {
      const r = await h.wearPieces(n, ids);
      const added = r?.added || 0, story = left.story + (r?.story || 0), watch = left.watch + (r?.watch || 0), skipped = rows.length - added - story - watch;
      const text = [added ? h.tv('ostWearDone', {n:added, button:h.t('generate')}) : h.t('ostWearNone'), story ? h.tv('ostWearStory', {n:story}) : '', watch ? h.tv('ostWearWatch', {n:watch}) : '',
        added && skipped > 0 ? h.tv('ostWearSkip', {n:skipped}) : '', added ? staysText(h, staysOn(n, Array.isArray(r?.ids) ? r.ids : ids)) : ''];   // save-safety-3: what stays on
      S.msg = {n, kind:added ? 'ok' : 'bad', text:text.filter(Boolean).join(' '), wear:true};
    } catch (e) { S.msg = {n, kind:'bad', text:String(e?.detail || e?.code || e)}; }
    h.render();
  }
  function action(name, el, h) {
    if (!name || !name.startsWith('ost')) return false;
    const n = S.n, d = dataOf(h, n)?.d;
    switch (name) {
      case 'ostOpen': S.open = true; h.render(); h.scrollTo?.('ost-zone'); return true;
      case 'ostClose': S.open = false; S.save = null; drop3d(); h.render(); return true;   // frees the 3D stage, its WebGL context and the pictures
      case 'ost3d': {   // the big button (on, or Try again) and the small switch (off); the choice is kept
        const on = el.dataset.go === '1';
        window.Stage3D?.setEnabled?.(on);
        S.failed3d = false;
        if (!on) drop3d();
        h.render(); return true;
      }
      case 'ostWho': stopThumbs(); S.n = Number(el.dataset.who) === 1 ? 1 : 0; S.save = null; S.msg = null; S.page = 1; h.render(); return true;
      case 'ostRetry': void load(h, n, true); return true;
      case 'ostTab': stopThumbs(); S.tab = el.dataset.tab || 'top'; S.sub = ''; S.page = 1; h.render(); return true;
      case 'ostPlace': stopThumbs(); S.tab = el.dataset.place || 'top'; S.sub = ''; S.page = 1; h.render(); return true;
      case 'ostSub': stopThumbs(); S.sub = el.dataset.slot || ''; S.page = 1; h.render(); return true;
      case 'ostOwned': stopThumbs(); S.owned = !S.owned; S.page = 1; h.render(); return true;
      case 'ostMore': stopThumbs(); S.page++; h.render(); return true;
      case 'ostReset': stopThumbs(); S.q = ''; S.owned = false; S.sub = ''; S.page = 1; h.render(); return true;
      case 'ostPut': {
        if (!d || h.blocked()) return true;
        const x = index(n).get(el.dataset.id);
        if (!x) return true;
        const has = S.look[n].some(y=>y.id === x.v.id);
        if (has && String(el.getAttribute?.('class') || '').includes('ost-card-main')) { S.look[n] = S.look[n].filter(y=>y.id !== x.v.id); S.check = null; }   // a second click takes it off
        else if (put(h, n, x.v, x.m)) S.msg = null;
        else S.pick[n].set(x.m.key, x.v.id);
        h.render(); return true;
      }
      case 'ostDel': if (!h.blocked()) { S.look[n] = S.look[n].filter(x=>x.id !== el.dataset.id); S.msg = null; } h.render(); return true;
      case 'ostClear': if (!h.blocked()) { S.look[n] = []; S.from[n] = ''; S.msg = null; } h.render(); return true;
      case 'ostLook': {
        const l = (d?.looks || []).find(x=>x.id === el.dataset.id);
        if (l && !h.blocked()) { S.look[n] = l.kits.map(([id, state])=>({id, state})); S.from[n] = l.name; S.msg = {n, kind:'ok', text:h.tv('ostLoaded', {name:l.name})}; }
        h.render(); return true;
      }
      case 'ostSaveOpen': if (d) S.save = {n, slot:'', label:''}; S.msg = null; h.render(); return true;
      case 'ostSaveCancel': S.save = null; h.render(); return true;
      case 'ostSaveGo': void saveGo(h); return true;
      case 'ostWear': if (!h.blocked()) void wear(h); return true;
      default: return false;
    }
  }
  function input(el, h) {
    if (el?.id !== 'ost-q') return false;
    S.q = String(el.value || '').slice(0, 40); S.page = 1; stopThumbs(); h.render();
    const i = h.find('#ost-q'); if (i) { i.focus?.(); i.setSelectionRange?.(i.value.length, i.value.length); }
    return true;
  }
  function change(el, h) {
    if (el?.id === 'ost-slot' && S.save) { S.save.slot = el.value; S.msg = null; h.render(); return true; }
    if (el?.id === 'ost-label' && S.save) { S.save.label = el.value; h.render(); return true; }
    return false;
  }
  // a different save: everything picked for the old one goes (its pieces and states belong to that save)
  function reset() { S.data = [null, null]; S.idx = [null, null]; S.look = [[], []]; S.pick = [new Map(), new Map()]; S.from = ['', '']; S.save = null; S.msg = null; S.check = null; }
  // 2026-12-11 review (page-logic-3): the save was read again (a new revision after Prepare changes, a download): its data
  // (free outfit places, owned and worn pieces) is asked again when the studio draws; the studio and the look stay
  function reload() { S.data = [null, null]; S.idx = [null, null]; S.check = null; }
  window.OutfitStudio = Object.freeze({zone, action, input, change, after, reset, reload, _state:S});
})();
