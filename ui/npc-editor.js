'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-23 Custom Build, the NPC Editor (Trial): its frame round the studio (tabs, the second row of buttons, the four columns) and the ONE switch
// board of its buttons: ui/app.js hands every data-action nl?X... and every field nl-... to it, and the file that owns it answers:
//   nlw... NpcWindows (ui/npc-windows.js, and the windows' own files), nlp... NpcPlaces (npc-places.js), nll... NpcLook (npc-look.js),
//   nlr... NpcWardrobe (npc-wardrobe.js), nlc... NpcCustom (npc-custom.js), nlf... this file. Fields: nl-w-..., nl-p-..., nl-l-..., nl-r-..., nl-c-..., nl-f-...
// 2026-12-24 FRAME (the owner: "photocopy of him, with every tab ... whatever you press, it have to function"): this file draws
//   tabs(h, at)       row 1's four tabs: NPC Editor | Image Maker (AI Detection) | Wardrobe (the studio's pages) | Discover (Share codes)
//   row2(h, n)        row 2: the 18+ switch, NPCs (n), Outfits (n), Tattoos, Import code, Import XML, Surprise me, Non-stop, Wild ideas,
//                     My looks, Look # with Go, Photo, Report a test, ?. A window of another file opens when it is there; else the old way
//   ward(h, at)       the Wardrobe tab's line: My looks, Save slots (NpcWardrobe), Ready outfits, My wardrobe, Create your outfit, Clothes shop,
//                     NPC clothes (the studio's hosted pages)
//   figTop / figViews the buttons on the figure (look-builder.js stage() asks): Game look | Alive | Relaxed on top; under it the views, then
//                     Body Sliders (ours) and Chrome Hearts, then Spin, Photo, Lock
//   fig               {gameLook(on), alive(on), relaxed(on), eyeGlow(on), state()}: what the figure does, for the other files too
// h of row2/tabs/ward: app.js csHost(); of action/input: lbHost() (cs: csHost()). Nothing here writes to a save: every button goes to a way that exists.
(() => {
  const to = {w:()=>window.NpcWindows, p:()=>window.NpcPlaces, l:()=>window.NpcLook, r:()=>window.NpcWardrobe, c:()=>window.NpcCustom};
  const LB = () => window.LookBuilder || null, L = () => window.LookBuilder?._state || null, D = () => window.NpcData || null;
  const S = {outN:new Map(), outAsk:new Set(), fig:{game:null, alive:null, relaxed:true, eyes:false}, was:null};
  const win = name => !!window.NpcWindows?._pages?.has?.(name);
  const who = () => L()?.n === 1 ? 1 : 0;
  const lbw = (k, v) => { try { const A = LB()?.api; return A ? A.w(k, v) : ''; } catch { return ''; } };

  // ---- the counts of row 2: the NPCs of the character shown (NpcData.people), its outfits (outfits().total, asked once per character and 18+)
  function counts(h) {
    const lb = h.lbh?.() || h, Dt = D(), n = who(); if (!Dt) return {npcs:0, outfits:0};
    const P2 = window.NpcPeople; if (P2?.count && P2?.outfits) { try { return {npcs:Number(P2.count(lb, n)) || 0, outfits:Number(P2.outfits(lb, n)) || 0}; } catch { /* the big lists below */ } }   // (D's numbers: the same the windows show)
    let npcs = 0; try { const P = Dt.people(lb); if (P) npcs = P.people.filter(p=>p.who === n).length; } catch { /* not yet */ }
    const k = n + '|' + Dt.adult();
    if (!S.outN.has(k) && !S.outAsk.has(k) && (!lb.MOCK || window.NpcDemo)) {
      S.outAsk.add(k);
      Promise.resolve(Dt.outfits(lb, {who:n, start:0, count:1})).then(r=>{ S.outN.set(k, Number(r?.total) || 0); const b = typeof document !== "undefined" && document.querySelector("#nlf-outfits"); if (b && k === who() + '|' + Dt.adult()) b.outerHTML = row2Btn(h, 'outfits', S.outN.get(k)); }, ()=>{ S.outAsk.delete(k); });
    }
    return {npcs, outfits:S.outN.get(k) || 0};
  }
  const num = v => v ? ` <b>${Number(v).toLocaleString()}</b>` : '';
  const b2 = (h, id, act, label, ic, more = '', cls = '') => `<button type="button" class="nlf-b${cls}" id="${id}" data-action="${act}"${more}>${ic ? h.icon(ic) : ''}<span>${label}</span></button>`;
  const row2Btn = (h, k, v) => k === 'outfits' ? b2(h, 'nlf-outfits', 'nlfOpen', h.esc(h.t('nlfOutfits')) + num(v), 'shirt', ' data-win="outfits"') : b2(h, 'nlf-npcs', 'nlfOpen', h.esc(h.t('nlfNpcs')) + num(v), 'users', ' data-win="npcs"');

  // ---- row 1: the four tabs. at: 'npc' | 'ward' | 'image' | 'disc' (the last two are pages of their own: bar() is the line of tabs over them)
  function tabs(h, at) {
    const e = h.esc, info = h.info?.()?.has, tab = (id, act, k, on, more = '') => `<button type="button" role="tab" class="nlf-tab${on ? ' on' : ''}" id="nlf-tab-${id}" data-action="${act}"${more} aria-selected="${on}">${e(h.t(k))}</button>`;
    return `<nav class="nlf-tabs" id="nlf-tabs" role="tablist" aria-label="${e(h.t('nlfTabs'))}">`
      + tab('npc', 'nlfTab', 'nlfTabNpc', at === 'npc', ' data-tab="npc"')
      + (info?.has?.('aidetect') ? tab('image', 'edCat', 'nlfTabImage', at === 'image', ' data-cat="aidetect"') : '')
      + tab('ward', 'nlfTab', 'nlfTabWard', at === 'ward', ' data-tab="ward"')
      + (window.ShareCodes ? tab('disc', 'edCat', 'nlfTabDisc', at === 'disc', ' data-cat="share"') : '') + '</nav>';
  }
  const bar = (h, at) => `<div class="nlf-topbar">${tabs(h, at)}</div>`;

  // Image Maker and Discover opened from here: their line of tabs stands at the top, right under the page's own bar
  function toBar(tries = 60) {
    if (typeof document === 'undefined' || typeof requestAnimationFrame !== 'function') return;
    const a = document.querySelector?.('.nlf-topbar'); if (!a?.getBoundingClientRect) { if (tries > 0) requestAnimationFrame(()=>toBar(tries - 1)); return; }
    const top = a.getBoundingClientRect().top, p = document.querySelector('html.phone .phone-bar')?.offsetHeight || 0, low = p ? p + 56 : 64;   // (the categories' slim bar; a phone has its own bar above it)
    if (top < low || top > low + 60) scrollTo({top:Math.max(0, scrollY + top - low - 10)});
  }

  // (a photo of the figure: off without its model, and why)
  function photoState(h, n) {
    const off = (()=>{ try { const A = LB()?.api; return !A || !A.use3d(h.lbh?.() || h) || A.noModel(n, L()?.look?.[n]?.face); } catch { return true; } })();
    return {off, why:!off ? '' : LB()?.api?.use3d?.(h.lbh?.() || h) ? lbw('noModel') : lbw('show3d', {who:lbw(n ? 'jason' : 'lucia')})};
  }
  // the end of row 2 for More: a studio under 1060 px has no room for it in the row (css shows them in one place only)
  function more(h, n) {
    const e = h.esc, P = photoState(h, n), b = (id, act, ic, word, attr) => `<button type="button" class="sto-btn small nlf-narrow" id="${id}" data-action="${act}"${attr}>${h.icon(ic)}<span>${e(word)}</span></button>`;
    return b('nlf-m-photo', 'lkbPhoto', 'camera', lbw('photo') || 'Photo', P.off ? ` disabled title="${e(P.why)}"` : '') + b('nlf-m-report', 'nlfOpen', 'chat', h.t('nlfReport'), ' data-win="report"');
  }
  // ---- row 2
  function row2(h, n) {
    const e = h.esc, st = L(), off = h.blocked?.(), Dt = D(), c = counts(h);
    const adult = Dt ? `<button type="button" class="nlf-18${Dt.adult() ? ' on' : ''}" id="nlf-18" data-action="nlfAdult" role="switch" aria-checked="${Dt.adult()}" title="${e(h.t('nl18Tip'))}"><span class="nlf-knob" aria-hidden="true"></span><span>${e(h.t('nl18'))}</span></button><span class="nlf-sep" aria-hidden="true"></span>` : '';
    const {off:photoOff, why:photoWhy} = photoState(h, n);
    return `<div class="nlf-row2" id="nlf-row2" role="toolbar" aria-label="${e(h.t('nlfTools'))}">${adult}`
      + row2Btn(h, 'npcs', c.npcs) + row2Btn(h, 'outfits', c.outfits)
      + b2(h, 'nlf-tattoos', 'nlfOpen', e(h.t('nlfTattoos')), 'edit', ' data-win="tattoos"')
      + b2(h, 'nlf-code', 'nlfOpen', e(h.t('nlfImport')), 'download', ' data-win="code"')
      + b2(h, 'nlf-xml', 'nlfOpen', e(h.t('nlfXml')), 'grid', ' data-win="xml"')
      + `<span class="nlf-sep" aria-hidden="true"></span>`
      + b2(h, 'nlf-surprise', 'lkbSurprise', e(lbw('surprise') || 'Surprise me'), 'sparkle', off ? ' disabled' : '')
      + b2(h, 'nlf-nonstop', 'lkbNonstop', e(lbw('nonstop') || 'Non-stop'), '', ` aria-pressed="${!!st?.nonstop}"${off ? ' disabled' : ''}`, st?.nonstop ? ' on' : '')
      + b2(h, 'nlf-ideas', 'nlfOpen', e(lbw('ideas') || 'Wild ideas'), 'star', ' data-win="ideas"' + (off ? ' disabled' : ''))
      + b2(h, 'nlf-mine', 'nlfOpen', e(lbw('mine') || 'My looks'), 'folder', ' data-win="mylooks"')
      + `<span class="nlf-lookno"><input id="nl-f-lookno" type="number" min="1" inputmode="numeric" placeholder="${e(lbw('lookNo') || 'Look #')}" aria-label="${e(lbw('lookNoHelp') || 'Look #')}" value="${e(st?.lookNo || '')}"><button type="button" class="nlf-b" id="nlf-lookgo" data-action="nlfLookGo"${off ? ' disabled' : ''}>${e(lbw('go') || 'Go')}</button></span>`
      + b2(h, 'nlf-photo', 'lkbPhoto', e(lbw('photo') || 'Photo'), 'camera', photoOff ? ` disabled title="${e(photoWhy)}"` : '')
      + `<span class="nlf-grow"></span>`
      + b2(h, 'nlf-report', 'nlfOpen', e(h.t('nlfReport')), 'chat', ' data-win="report"')
      + `<button type="button" class="nlf-b nlf-q" id="nlf-help" data-action="nlfOpen" data-win="help" title="${e(h.t('nlfHelp'))}" aria-label="${e(h.t('nlfHelp'))}"><b aria-hidden="true">?</b></button></div>`;
  }

  // ---- the Wardrobe tab's line. at: the key of the page on show ('looks', 'slots', 'oz:looks', 'oz:mine', 'oz:make', 'clothing', 'npcclothes')
  function wardList(h) {
    const has = h.info?.()?.has || new Set(), W = window.NpcWardrobe, own = (()=>{ try { return W?.tabs?.(h.lbh?.() || h) || []; } catch { return []; } })();
    const name = id => own.find(x=>x.id === id)?.name;
    return [['looks', name('looks') || h.t('nlfWLooks')], W && own.some(x=>x.id === 'slots') ? ['slots', name('slots') || h.t('nlfWSlots')] : null,
      has.has('outfits') ? ['oz:looks', h.t('csK_ready')] : null, has.has('outfits') ? ['oz:mine', h.t('csK_mine')] : null, has.has('outfits') ? ['oz:make', h.t('csK_make')] : null,
      has.has('clothing') ? ['clothing', h.t('csC_shop')] : null, has.has('npcclothes') ? ['npcclothes', h.t('csK_npc')] : null].filter(Boolean);
  }
  function ward(h, at) {
    const e = h.esc, L0 = wardList(h);
    return `<div class="nlf-ward" id="nlf-ward" role="tablist" aria-label="${e(h.t('nlfWardTabs'))}">` + L0.map(([id, label])=>{ const on = id === at;
      return `<button type="button" role="tab" class="nlf-wt${on ? ' on' : ''}" id="nlf-w-${id.replace(':', '-')}" data-action="nlfWard" data-id="${e(id)}" aria-selected="${on}" tabindex="${on || (!L0.some(x=>x[0] === at) && id === L0[0][0]) ? 0 : -1}">${e(label)}</button>`; }).join('') + '</div>';
  }

  // ---- A21: the version in the corner (app.js csHost version() when it has it, else the menu's own line of it)
  function version(h) {
    let v = ''; try { v = String(h.version?.() || (typeof document !== 'undefined' && document.querySelector('.side-foot .edition .mono')?.textContent) || '').trim(); } catch { v = ''; }
    return /^[\w.+-]{1,24}$/.test(v) && v !== '—' ? `<span class="nlf-ver" id="nlf-ver">${h.esc(h.tv?.('nlfVer', {v}) || v)}</span>` : '<span class="nlf-ver" id="nlf-ver" hidden></span>';
  }
  // ---- the figure: what it does (stage3d.js through the Look builder's one figure)
  const stage = () => LB()?.fig?.() || null;
  const breathe = () => window.Stage3DBreathe || null;
  function state() {
    const st = stage(), s = (()=>{ try { return st?.settings?.() || null; } catch { return null; } })(), B = breathe();
    const game = S.fig.game ?? (s ? s.room !== false && s.light === 'studio' : true);
    const alive = S.fig.alive ?? (B ? B.on() && !!B.alive?.() : false);
    return {game, alive, relaxed:S.fig.relaxed, eyeGlow:S.fig.eyes, has3d:!!st};
  }
  const fig = Object.freeze({
    // studio light, its shadows and the wall behind; off: the night-and-neon room without a wall (both kept in this browser by stage3d.js)
    gameLook(on) { const st = stage(); S.fig.game = !!on; try { st?.set?.(on ? {room:true, light:'studio'} : {room:false, light:'neon'}); } catch { /* the stage's own problem */ } return state(); },
    // breathes, moves its weight, turns its head now and then (ui/stage3d-breathe.js); off: it stands still
    alive(on) { const B = breathe(); S.fig.alive = !!on; try { B?.set?.(!!on); B?.alive?.(!!on); } catch { /* no breathing here */ } return state(); },   // (off: it stands still, no breathing either)
    // arms down (on) or the files' own stand, arms out (off)
    relaxed(on) { const st = stage(); S.fig.relaxed = !!on; try { st?.setPose?.(on ? 'relaxed' : 'rest'); } catch { /* the stage's own problem */ } return state(); },
    // the eyes shine a little: only on the figure, never in the save
    eyeGlow(on) { const st = stage(); S.fig.eyes = !!on; try { st?.stage?.eyeGlow?.(!!on); } catch { /* the stage's own problem */ } return state(); },
    state});
  // after a new figure was made (it starts relaxed, still, with its own room): what the user chose is put on it again, once
  function keepFig() {
    const st = stage(); if (st && S.fig.eyes) { try { st.stage?.eyeGlow?.(true); } catch { /* later */ } }   // (a new body or eye picture: the light follows it)
    if (!st || st === S.was) return; S.was = st;
    try { if (!S.fig.relaxed) st.setPose?.('rest'); if (S.fig.eyes) st.stage?.eyeGlow?.(true); if (S.fig.alive && breathe()?.alive) breathe().alive(true); } catch { /* later */ }
  }
  function figTop(A, h, n) {
    const e = h.esc, s = state(), t = (k, on) => `<button type="button" class="nlf-ft${on ? ' on' : ''}" id="nlf-fig-${k}" data-action="nlfFig" data-k="${k}" aria-pressed="${on}" title="${e(h.t('nlfFigTip_' + k))}">${e(h.t('nlfFig_' + k))}</button>`;
    return `<div class="nlf-figtop" id="nlf-figtop" role="group" aria-label="${e(h.t('nlfFigWays'))}">${t('game', s.game)}${t('alive', s.alive)}${t('relaxed', s.relaxed)}</div>`;
  }
  // cams: the Look builder's own buttons (views, Spin, Photo, Lock view), kept as they are and put in his order with ours between them
  function figViews(A, h, n, cams) {
    const parts = String(cams || '').split(/(?=<button)/), late = /id="lkb-cam-(?:spin|photo|lock)"/, e = h.esc;
    const views = parts.filter(p=>!late.test(p)).join(''), rest = parts.filter(p=>late.test(p)).join('');
    const ours = `<button type="button" class="lkb-cam nlf-vb" id="nlf-sliders" data-action="lkbBody">${e(h.t('nlfSliders'))}</button>`
      + `<button type="button" class="lkb-cam nlf-vb" id="nlf-chrome" data-action="nlfChrome">${e(h.t('nlfChrome'))}</button>`;
    return `${views}<span class="nlf-vsep" aria-hidden="true"></span>${ours}<span class="nlf-vsep" aria-hidden="true"></span>${rest}`;
  }

  // ---- the buttons of this file
  // a window of another file when it is there; else the way that was there before (nothing is ever a dead button)
  const OLD = {npcs:['go', 'characters'], outfits:['oz', 'looks'], tattoos:['tats'], code:['paste'], xml:['paste'], ideas:['lkb', 'lkbIdeas'], mylooks:['lkb', 'lkbMine'], help:['lkb', 'lkbHelp'],
    report:['discord'], find:['find', 'chrome hearts']};
  function openWin(name, el, h, cs) {
    if (win(name)) { window.NpcWindows.open(h, name, el?.dataset?.arg ?? null); return true; }
    const [how, what] = OLD[name] || [], St = window.Studio;
    if (how === 'lkb') { LB()?.action?.(what, {dataset:{}}, h); return true; }
    if (!cs || !St) return false;
    if (how === 'go') { St.action('csCat', {dataset:{to:what}}, cs); return true; }
    if (how === 'oz') { St.action('csOz', {dataset:{tab:what}}, cs); return true; }
    if (how === 'tats') { St.tats?.(cs); return true; }
    if (how === 'paste') { if (!St._state.paste) St.action('csPasteBox', {dataset:{}}, cs); else cs.find?.('#ap-text')?.focus?.(); return true; }
    if (how === 'discord') { (cs.find?.('[data-action="openDiscord"]') || null)?.click?.(); return true; }   // (the page's own Discord button: the report is made there by hand)
    if (how === 'find' && what) { St.input({id:'cs-q', value:what}, cs); const i = cs.find?.('#cs-q'); if (i) i.value = what; return true; }
    return false;
  }
  function act(name, el, h, cs) {
    const d = el?.dataset || {};
    switch (name) {
      case 'nlfAdult': { const Dt = D(); if (!Dt) return true;
        if (Dt.adult()) { const st = L(); if (st?.msg) st.msg = null; LB()?.api?.drop18?.(h); Dt.setAdult(h, false); return true; }      // (off: no line may name such a piece any more)
        const yes = () => Dt.setAdult(h, true);
        if (window.AskBox) window.AskBox.ask({text:h.t('nl18Ask'), ok:h.t('nl18Yes')}, yes); else yes();
        return true; }
      // 2026-12-25 (the owner: "when I click down this tab, it has to show the real jeans"): on at once, no window between
      case 'nlfChrome': { const go = window.NpcPlaces?.chrome; if (go) void go(h).then(ok=>{ if (!ok) openWin('find', el, h, cs); }); else openWin('find', el, h, cs); return true; }
      case 'nlfOpen': openWin(String(d.win || ''), el, h, cs); return true;   // (always its own: an nl action nobody answers would go on to the page's other handlers)
      case 'nlfLookGo': { const v = String((cs || h).find?.('#nl-f-lookno')?.value ?? L()?.lookNo ?? '').replace(/\D/g, '').slice(0, 5); LB()?.input?.({id:'lkb-lookno', value:v}, h); LB()?.action?.('lkbLookNo', {dataset:{}}, h); return true; }
      case 'nlfTab': window.Studio?.tab?.(cs, d.tab === 'ward' ? 'ward' : 'npc'); if (typeof requestAnimationFrame === 'function') requestAnimationFrame(()=>window.Studio?.toView?.()); return true;
      case 'nlfWard': window.Studio?.ward?.(cs, String(d.id || '')); return true;
      case 'nlfFig': { const s = state(), k = d.k;
        if (k === 'game') fig.gameLook(!s.game); else if (k === 'alive') fig.alive(!s.alive); else if (k === 'relaxed') fig.relaxed(!s.relaxed); else return true;
        const b = (cs || h).find?.('#nlf-fig-' + k); if (b) { const on = !!state()[k]; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); }
        return true; }
      default: return /^nlf[A-Z]/.test(name);   // (an unknown one of this file does nothing, never something else)
    }
  }
  function inp(el, h) {
    if (el?.id === 'nl-f-lookno') { LB()?.input?.({id:'lkb-lookno', value:el.value}, h); return true; }
    return false;
  }
  const own = {action:act, input:inp};
  const action = (name, el, h, cs) => { const k = name[2], X = to[k]?.(); return !!(k === 'f' ? own.action(name, el, h, cs) : X?.action?.(name, el, h, cs)); };
  const input = (el, h, cs) => { const k = el.id[3], X = to[k]?.(); return !!(k === 'f' ? own.input(el, h, cs) : X?.input?.(el, h, cs)); };
  // after each drawing of the Look builder: a new figure gets the user's choices; Enter in Look # goes
  let keyed = false;
  function after() {
    keepFig();
    if (keyed || typeof document === 'undefined' || !document.addEventListener) return; keyed = true;
    document.addEventListener('keydown', ev=>{ if (ev.key !== 'Enter' || ev.target?.id !== 'nl-f-lookno') return; ev.preventDefault?.(); document.getElementById('nlf-lookgo')?.click?.(); });
    // the mouse wheel moves row 2 and the Wardrobe line sideways when they are longer than the room (a laptop, a phone), not the page
    document.addEventListener('wheel', ev=>{ const r = ev.target?.closest?.('#nlf-row2, #nlf-ward, #nlf-tabs, #lkb-shelf .lkb-chips'); if (!r || r.scrollWidth <= r.clientWidth + 1 || Math.abs(ev.deltaX) > Math.abs(ev.deltaY)) return;
      const was = r.scrollLeft; r.scrollLeft += ev.deltaY; if (r.scrollLeft !== was) ev.preventDefault?.(); }, {passive:false});
  }
  window.NpcEditor = Object.freeze({action, input, after, tabs, bar, toBar, row2, more, ward, wardList, version, figTop, figViews, fig, counts, _state:S});
})();
