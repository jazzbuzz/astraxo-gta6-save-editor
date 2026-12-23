'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-23 The studio's one search finds EVERYTHING (the owner: "They can have a search bar and equip anything"). Under the bar, beside the
// Look builder's own hits (clothes, costume pieces, faces, hair, tattoos: its shelf), the best few of the ready-made outfits (uniforms too),
// the Clothes shop, NPC clothes, Character Swap's people (street people with their model code) and the Quick shapes of Body sliders, each a
// small group: a picture, the name, ONE click to wear ("Wear now": the Look builder's own take(), so it shows on the figure and goes into the
// changes as a pick of its shelf does; a shape: Body sliders' own Quick shape), and "Show all N" (that page, with the same words). The best
// group first. Nothing found anywhere: the nearest names, "Paste a code" for a code, and "Ask in Discord" (the sidebar's own button).
// It reads the pages' own lists and writes nothing itself; it keeps the last result only, so a letter typed searches once.
//   window.SearchAll = {html(h, q, n) -> html, act(name, el, h, n) -> bool, groups(h, q, n) -> [{id, total, best, rows}], ids}
//   h: ui/app.js csHost() (lbh, oz, ozHost, nw, body, menu, find, t, tv, esc, icon, pool)
(() => {
  const SHOW = 3, WK = ['lucia', 'jason'], HEX8 = /^[0-9a-f]{8}$/;
  // nothing sexual is offered here (as the Look builder and the Outfits page leave such names out)
  const ADULT = /\+ ?18|\b18\+|\b(nud(e|ist)|naked|g-?string|thong(?!\s+(?:flip|sandal))|lingerie|strip(per|tease)|pasties|topless|xxx|underwear|briefs|panties|boxers)\b/i;
  // what players call the Quick shapes besides their names (English, as players type them in every language)
  const SHAPE = {slim:'slim thin skinny slender lean', fit:'fit toned', curvy:'curvy thick thicc', hourglass:'hourglass', strong:'strong muscular buff',
    full:'full big heavy chubby fat plus size', athletic:'athletic sporty', bodybuilder:'bodybuilder bodybuilding muscular huge', strongman:'strongman strong big', heavy:'heavy big fat chubby'};
  const S = {key:'', groups:[], items:new Map(), tried:new Set()};
  const SW = () => window.SearchWords || null;
  const word = (h, k, v) => { const s = v ? h.tv(k, v) : h.t(k); return typeof s === 'string' ? s : ''; };
  const codeOf = id => (/(?:^|_)([0-9a-f]{8})(?:_|$)/i.exec(String(id || '')) || [])[1] || '';
  const once = (k, fn) => { if (S.tried.has(k)) return; S.tried.add(k); try { void fn(); } catch { /* the page is not there */ } };
  const LBt = (h, n, use, item) => window.LookBuilder?.take ? window.LookBuilder.take(h.lbh(), n, use, item) : null;

  // ---- where each group reads its list, how the search reads one of it, its card and its one click
  function ozModel(h, n) {
    const O = h.oz?.(), H = O?._model ? h.ozHost?.() : null; if (!H) return null;
    if (!H.data?.(n)) { once('oz:' + n + ':' + (H.selected?.() ?? ''), ()=>H.load?.()); return null; }
    try { return O._model(H, n); } catch { return null; }
  }
  // a list made from a page's own list once, while that list (and the language) stays the same: SearchWords keeps the words of each item with it
  const MEMO = new Map();
  function memo(k, raw, fn, h) {
    if (!raw) return [];
    const lang = h.t?.('csName') || '', m = MEMO.get(k);
    if (m && m.raw === raw && m.lang === lang) return m.list;
    const list = fn(raw); MEMO.set(k, {raw, lang, list}); return list;
  }
  const SRC = [
    {id:'outfits', icon:'hanger', all:'outfits',
      list:(h, n)=>memo('oz' + n, ozModel(h, n)?.looks, L=>L.filter(v=>v.group !== 'adult' && !v.blur && !ADULT.test(v.name || '') && (v.look || []).some(r=>HEX8.test(r[0]))), h),
      how:{name:v=>v.name, text:v=>v.words}, sub:(h, n, v)=>word(h, 'saPieces', {n:v.count || v.look.length}),
      pic:(h, n, v)=>{ const H = h.ozHost(), r = v.look.find(y=>y[2]) || v.look[0];
        return v.pic && H.photos ? H.picBox('o', {pic:v.pic, credit:'own'}) : r ? H.picBox('g', {pic:r[2] || '', credit:'cloth', sg:`${WK[n]}/${r[0]}`, square:true}) : ''; },
      wear:(h, n, v)=>LBt(h, n, 'set', {name:v.name, list:v.look.filter(r=>HEX8.test(r[0])).map(r=>({id:r[0], name:r[1]}))})},
    {id:'shop', icon:'shirt', all:'clothing',
      list:(h, n)=>{ const P = h.pool?.(); if (!P) return []; const rows = P.shop(n); if (!rows) { once('shop:' + n + ':' + (h.ozHost?.()?.selected?.() ?? ''), ()=>P.shopLoad(n)); return []; }
        return memo('shop' + n, rows, R=>R.flatMap(r=>r.fams.filter(f=>f.pieces.length && !ADULT.test(f.name || r.name || '')).map(f=>({r, f, name:f.name || r.name || ''}))), h); },
      how:{name:x=>x.name, text:x=>x.f.text, codes:x=>x.f.pieces.map(p=>p.item).join(' '), kind:x=>x.r.head},
      sub:(h, n, x)=>{ const own = x.f.pieces.filter(p=>p.owned).length; return own ? word(h, 'saHave', {n:own, m:x.f.pieces.length}) : x.f.pieces.length > 1 ? word(h, 'saColours', {n:x.f.pieces.length}) : ''; },
      pic:(h, n, x)=>h.pool?.()?.shopArt?.(n, x.f.pieces.find(p=>p.worn) || x.f.pieces[0]) || '',
      wear:(h, n, x)=>{ const p = x.f.pieces.find(y=>y.worn) || x.f.pieces.find(y=>y.owned) || x.f.pieces[0]; return HEX8.test(String(p?.item || '')) ? LBt(h, n, 'piece', {id:p.item, name:x.name}) : null; }},
    {id:'npc', icon:'users', all:'npcclothes',
      list:(h, n)=>{ const N = h.nw?.(); if (N?.load && !N.offers?.(n)?.length) once('nw:' + (h.ozHost?.()?.selected?.() ?? ''), ()=>N.load()); return memo('nw' + n, N?.offers?.(n), L=>L.filter(p=>HEX8.test(p.kit || '') && !ADULT.test(p.name || '')), h); },
      how:{name:p=>p.name, text:p=>[p.kit, ...(p.wearers || [])].join(' '), codes:p=>p.kit, kind:p=>[p.slotName || '', p.group || ''].join(' ')},
      sub:(h, n, p)=>word(h, 'saCode', {code:p.kit.toUpperCase()}),
      pic:(h, n, p)=>h.nw?.()?.pic?.(n, p, 'shirt') || '',
      wear:(h, n, p)=>LBt(h, n, 'piece', {id:p.kit, name:p.name})},
    {id:'people', icon:'user', all:'characters',
      list:(h, n)=>memo('ch' + n, h.lbh?.()?.chLooks?.(), L=>L.filter(l=>l && l.inv === n && l.id && !l.only && !ADULT.test(l.name || '')), h),
      how:{name:l=>l.name, text:l=>`${l.aka || ''} ${String(l.id || '').replace(/_/g, ' ')}`, codes:l=>`${l.id} ${codeOf(l.id)}`},
      // Character Swap's own rule: the checked ones (and the ones players saw work) first, the others in its closed "Not checked yet" tab, here marked so
      order:list=>[...list.filter(l=>!loose(l)), ...list.filter(loose)],
      sub:(h, n, l)=>[codeOf(l.id) ? word(h, 'saCode', {code:'0x' + codeOf(l.id).toUpperCase()}) : '', loose(l) ? word(h, 'saLoose') : ''].filter(Boolean).join(' · '),
      pic:(h, n, l)=>h.lbh?.()?.ch?.()?.face?.(n, l.id) || '',
      wear:(h, n, l)=>LBt(h, n, 'person', {look:l.id, name:l.name})},
    {id:'shapes', icon:'user', all:'bodyed',
      list:(h, n)=>memo('bd' + n, window.BodyPage?.quick ? SHAPES[n] || (SHAPES[n] = window.BodyPage.quick(n) || []) : null, ids=>{ const T = window.UI_COPY || {};
        return ids.map(id=>({id, name:word(h, 'bdQ_' + id) || id, text:`${T.en?.['bdQ_' + id] || ''} ${SHAPE[id] || ''} ${id}`})); }, h),
      how:{name:x=>x.name, text:x=>x.text}, sub:h=>word(h, 'saShape'), pic:()=>'',
      wear:(h, n, x)=>{ const B = window.BodyPage; if (!B?.action) return null; B.side?.(n); B.action('bdQuick', {dataset:{id:x.id}}, h.body()); h.render?.(); return {ok:true}; }},
  ];
  const SHAPES = [null, null];
  const loose = l => l.sure === '' && !l.seen;

  // ---- the groups for words q of character n: kept while the same words and lists come again
  function groups(h, q, n) {
    const sw = SW(), text = String(q || '').trim(); if (!sw || !text || sw.isCode(text)) return [];
    const t0 = typeof performance !== 'undefined' ? performance.now() : 0;
    const lists = SRC.map(s=>{ try { return s.list(h, n); } catch { return []; } });
    if (S.key === text + '\u0001' + n && S.lists?.every((l, i)=>l === lists[i])) return S.groups;
    const out = [];
    S.items = new Map();
    SRC.forEach((s, i)=>{
      let hits = lists[i].length ? sw.rank(lists[i], text, s.how) : [];
      if (!hits.length) return;
      if (hits.how === 'part') return;   // (a part of the words only: the shelf says so; a group of half-fits is noise)
      if (s.order) { const how = hits.how; hits = s.order(hits); hits.how = how; }   // (its own order keeps what kind of hits they are: a guessed typing mistake)
      const top = hits[0], best = sw.score(s.how.name(top), s.how.text?.(top) || '', text, s.how.codes?.(top) || '', s.how.kind?.(top) || '');
      const rows = hits.slice(0, SHOW).map((x, k)=>{ const id = `${s.id}:${k}`; S.items.set(id, {s, x}); return {id, x}; });
      out.push({id:s.id, src:s, total:hits.length, best, rows, typo:hits.how === 'typo'});
    });
    // a typing mistake is guessed in a list only when nothing in it fits; a group of guesses beside groups that fit is noise ("dook": Story look, Rook)
    const fits = out.filter(g=>!g.typo), keep = fits.length ? fits : out;
    keep.sort((a, b)=>(a.typo - b.typo) || b.best - a.best || SRC.indexOf(a.src) - SRC.indexOf(b.src));
    S.key = text + '\u0001' + n; S.lists = lists; S.groups = keep; S.ms = t0 ? performance.now() - t0 : 0;   // (S.ms: how long the last search of all groups took, for the checks)
    return keep;
  }

  // 2026-12-23 leads (a player asked the owner): a thing that can't be picked alone but comes with a ready outfit. The camouflage face paint
  // (skin layer 1b7ebd54, engine/neon_outfits.py OWN_NAMES) is worn only in Jason's story outfit "Bird in the Hand" (with the green
  // night-vision goggles 94cb20e2), it has no drawing record of its own: one line first, its button opens that outfit (on Lucia: Jason's)
  const LEADS = [{re:/\b(?:camo(?:uflage)?|war)\b.*\bpaint\b|\bface ?paint\b|\bcamo(?:uflage)? (?:face|make ?up)\b/i, who:1, outfit:'Bird in the Hand', say:'saLeadCamo'}];
  const leadOf = q => LEADS.find(x=>x.re.test(String(q || '')));
  function lead(h, q, n) {
    const L = leadOf(q); if (!L) return '';
    const e = h.esc, other = n !== L.who;
    return `<p class="sa-lead" id="sa-lead" role="status"><span>${e(word(h, L.say + (other ? 'J' : '')))}</span><button type="button" class="sw-near sa-lead-go" id="sa-lead-go" data-action="csFoundAll" data-to="lead">${e(word(h, other ? 'saLeadToJ' : 'saLeadGo'))}</button></p>`;
  }
  // ---- drawing: one strip under the bar, a group a column (CSS: ui/search-words.css)
  function html(h, q, n) {
    const e = h.esc, G = groups(h, q, n), ld = lead(h, q, n);
    if (!G.length) return ld;
    return ld + `<div class="sa" id="sa-groups" role="group" aria-label="${e(word(h, 'saAlso'))}">` + G.map(g=>{
      const s = g.src, title = word(h, 'saG_' + s.id);
      const rows = g.rows.map(({id, x})=>{ let pic = ''; try { pic = s.pic(h, n, x) || ''; } catch { pic = ''; }
        const name = s.how.name(x), sub = (()=>{ try { return s.sub(h, n, x) || ''; } catch { return ''; } })();
        return `<li class="sa-card"><span class="sa-pic" aria-hidden="true">${pic || h.icon(s.icon)}</span><span class="sa-txt"><b title="${e(name)}">${e(name)}</b>${sub ? `<small>${e(sub)}</small>` : ''}</span>`
          + `<button type="button" class="sa-wear" id="sa-w-${e(id.replace(':', '-'))}" data-action="csFound" data-k="${e(id)}" aria-label="${e(word(h, 'saWearOne', {name}))}">${h.icon(s.id === 'shapes' ? 'check' : 'plus')}<span>${e(word(h, s.id === 'shapes' ? 'saUse' : 'saWear'))}</span></button></li>`; }).join('');
      const say = e(g.total > SHOW ? word(h, 'saAll', {n:g.total}) : word(h, 'saOpen'));   // (all of them shown already: the page itself)
      const all = `<button type="button" class="sa-all" id="cs-also-${s.all}" data-action="${s.all === 'characters' || s.all === 'bodyed' ? 'csFoundAll' : 'csAlso'}" data-to="${s.all}">${say}</button>`;
      return `<section class="sa-g" id="sa-g-${s.id}" aria-labelledby="sa-h-${s.id}"><h4 class="sa-h" id="sa-h-${s.id}">${h.icon(s.icon)}<span>${e(title)}</span><small>${g.total}</small></h4><ul class="sa-list">${rows}</ul>${all}</section>`;
    }).join('') + '</div>';
  }
  // nothing found anywhere (the shelf too): the nearest names of every list, "Paste a code" for a code, "Ask in Discord"
  function none(h, q, n) {
    const sw = SW(), text = String(q || '').trim(); if (!sw || !text) return '';
    const names = []; for (const s of SRC) { let l = []; try { l = s.list(h, n); } catch { l = []; } for (const x of l) names.push(s.how.name(x)); }
    const near = sw.near(names, text, {name:x=>x});
    return (h.find?.('#lkb-app .sw-none') ? '' : sw.none(text, near, h.esc, h.t, 'cs-q')) + (h.find?.('#nav-discord') ? `<p class="sa-ask"><span>${h.esc(word(h, 'saAskWhy'))}</span><button type="button" class="sw-near sa-dc" id="sa-ask" data-action="openDiscord">${h.esc(word(h, 'saAsk'))}</button></p>` : '');
  }

  // ---- a click: Wear now (csFound) or Show all for the pages outside the studio (csFoundAll); false: not ours
  function act(name, el, h, n) {
    const d = el?.dataset || {};
    if (name === 'csFound') {
      const it = S.items.get(String(d.k || '')); if (!it) return true;
      // the Look builder's take() starts its shelf anew (no words): the words of the bar come back, so the hits and this strip stay where they were
      const q = String(h.find?.('#cs-q')?.value || '').trim().slice(0, 60), again = () => { if (q && window.LookBuilder?._state && !window.LookBuilder._state.q) window.LookBuilder.input({id:'lkb-q', value:q}, h.lbh()); };
      let r = null; try { r = it.s.wear(h, n, it.x); } catch { r = null; }
      if (r && typeof r.then === 'function') r.then(again, ()=>{}); else again();
      return true;
    }
    if (name === 'csFoundAll') {
      const q = String(h.find?.('#cs-q')?.value || '').trim();
      if (d.to === 'bodyed') { window.BodyPage?.side?.(n); h.menu({cat:'bodyed'}); return true; }
      if (d.to === 'lead') { const L = leadOf(q), O = h.oz?.(); if (!L || !O) return true;   // the outfit's card on the Outfits page, for its character
        if (n !== L.who) h.setWho(L.who); window.OutfitStudio?.leave?.(); Object.assign(O._state, {tab:'looks', q:L.outfit, group:'all'}); h.go('outfits'); return true; }
      if (d.to === 'characters') {
        h.menu({cat:'characters'});
        const box = h.find?.('#ch-q-' + n);   // its own search box: as if the words were typed there
        if (box && q) { box.value = q.slice(0, 60); try { box.dispatchEvent(new Event('input', {bubbles:true})); } catch { /* the page's own draw shows all */ } }
        return true;
      }
    }
    return false;
  }
  // 2026-12-23 the words of a part of another character (/api/look_parts, kinds 'tattoos' and 'skin'), for the one search: what it is BY e.what
  // (Lucia's kind 'tattoos' is make-up, her 'skin' real tattoos), its body parts or make-up (lipstick, eye shadow, right hand), each in the
  // page's language and in English (the game's words players type anyway), and the body place of each zone (torso: chest, stomach)
  const ZONE = {torso:'chest stomach torso body', head:'head face', rarm:'arm right arm', larm:'arm left arm', rleg:'leg right leg', lleg:'leg left leg', legs:'legs leg', back:'back'};
  const PT = new WeakMap();   // (once an entry and a language: the search asks at every letter)
  function partText(h, e) {
    if (!e || !['tattoos', 'skin'].includes(e.kind)) return '';
    const lang = (typeof h?.t === 'function' ? h.t('lpP_neck') : '') || '', had = PT.get(e); if (had && had.lang === lang) return had.text;
    const text = partText0(h, e); PT.set(e, {lang, text}); return text;
  }
  function partText0(h, e) {
    const en = window.UI_COPY?.en || {}, own = k => (typeof h?.t === 'function' ? h.t(k) : '') || '', out = [];
    if (e.what === 'makeup') out.push('make-up makeup make up', own('lpKmakeup'), en.lpKmakeup || '');
    else if (e.what === 'tattoo') out.push('tattoo tattoos ink', own('lpKtattoos'), en.lpKtattoos || '');
    for (const p of e.parts || []) if (/^[a-z]+$/.test(p)) out.push(own('lpP_' + p), en['lpP_' + p] || '');
    for (const z of e.zones || []) out.push(ZONE[z] || '');
    return [...new Set(out.join(' ').split(/\s+/).filter(Boolean))].join(' ');
  }
  window.SearchAll = Object.freeze({html, none, act, groups, partText, ids:SRC.map(s=>s.id), _state:S});
})();
