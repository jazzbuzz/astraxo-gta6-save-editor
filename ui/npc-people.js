'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-24 Custom Build (Trial): the windows NPCs (all of them), Outfits (all of them, with the tab NPC faces) and Wild ideas, in the frame of
// ui/npc-windows.js. The lists come from window.NpcData (ui/npc-data.js); everything goes on only through LookBuilder.api.take (one draft, one way):
//   an NPC: pick -> h.npcCard(who, clothes) -> take 'person' {look, name, rows} (Face only: take ['face'], Face and hair: ['face', 'hair'])
//   an outfit: pick -> npcCard -> take 'clothes' {rows, name} (face and hair stay)
//   a face nobody knows here (look ''): its clothes can go on, and "Build from IDs" opens with all its codes; nothing made up is ever written
// Our own people that no NPC of the list stands for (Character Swap's looks, monsters, the street people of the players' lists) stand in the
// fitting group, so nothing of Character Swap is lost. After a put-on the window closes and one short line says what is on and what is missing.
// Copy code gives only our XO codes (window.XOCodes). Actions nlwN... and fields nl-w-n... (ui/npc-editor.js hands them to NpcWindows, which hands them here).
(() => {
  const STEP = 60, WK = ['lucia', 'jason'], HEX8 = /^[0-9a-f]{8}$/;
  const ND = () => window.NpcData || null, API = () => window.LookBuilder?.api || null, NW = () => window.NpcWindows || null;
  const S = {
    n:{q:'', group:'', more:STEP, unk:false},                 // NPCs
    o:{q:'', group:'', more:STEP, tab:'all'},                 // Outfits (tab: all | faces)
    f:{q:'', more:STEP, unk:false},                           // NPC faces
    i:{q:'', unk:false},                                      // Wild ideas
    busy:'', note:'', bad:false, twice:false, raf:0, h:null, typing:0,
  };
  const SHOW = new Map(), OUT = new Map(), PICK = new Map();
  const MEMO = [null, null], FMEMO = [null, null];      // (one list for each character: a search looks in the other one's too)
  // the groups of the lists (their names come in English from the data; the page shows them in the user's language)
  const GK = {'Demons & Aliens':'demons', 'Named Characters':'named', 'Story Characters':'story', 'Unique NPCs':'unique', 'Gangs & Crews':'gangs', 'Police & Service':'police',
    'Venue Staff':'venue', 'Workers':'workers', 'Tourists':'tourists', 'Ambient Crowd':'crowd', 'Special & MP':'special', 'Modded':'modded', 'Crazy mixes':'mixes',
    'Monster bodies':'monsters', 'All game characters':'all', 'Your pictures':'pics'};
  const PICS = 'Your pictures', MODDED = 'Modded';      // (the owner's wish: his one outfit of "Your pictures" stands under Modded)
  const gname = (h, g) => GK[g] ? h.t('nlnG_' + GK[g]) : String(g || '');
  const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
  const num = (h, v) => NW()?.ui.num(h, v) ?? String(v);
  const later = h => {
    if (S.raf) return;
    const go = () => { S.raf = 0; if (NW()?.isOpen()) NW().redraw(h || S.h); };
    S.raf = typeof requestAnimationFrame === 'function' ? requestAnimationFrame(go) : (Promise.resolve().then(go), 1);
  };
  const side = () => API()?.S?.n === 1 ? 1 : 0;
  const hits = (find, q) => { const w = norm(q).trim().split(/\s+/).filter(Boolean); return w.every(x=>find.includes(x)); };

  // ---- 2026-12-24 a code in the search (the owner: "search by code, or search for anything"): a piece's code (its first four signs are enough), several of
  // them, or a whole share code: who has it. null: the text is no code; {wait}: still asked
  const ASK = new Map();
  const whole = q => !!window.XOCodes?.any?.(q) || /^\s*SG[A-Z]{0,4}\d{1,3}-/i.test(q);
  function hexes(q) {
    const w = q.toLowerCase().split(/[\s,;+]+/).filter(Boolean).map(x=>x.replace(/^0x/, ''));
    if (!w.length || w.length > 24 || !w.every(x=>/^[0-9a-f]{4,8}$/.test(x))) return null;
    return (w.length > 1 ? w.every(x=>x.length === 8) : w[0].length === 8 || /^0x/i.test(q.trim()) || (/\d/.test(w[0]) && /[a-f]/.test(w[0]))) ? w : null;      // ("10002" is an NPC's number, "dead" a word)
  }
  function codeOf(h, text) {
    const q = String(text || '').trim(), hx = hexes(q); if (!q || (!hx && !whole(q)) || !ND()?.find) return null;
    const n = side(), k = n + '|' + ND().adult() + '|' + q; if (ASK.has(k)) return ASK.get(k);
    const r = {wait:true, codes:hx || [], looks:new Set(), npc:new Set(), face:new Set(), idea:new Set(), whole:false}, alt = [], use = [], long = !hx || (hx.length === 1 && hx[0].length === 8);
    ASK.set(k, r); if (ASK.size > 40) ASK.delete(ASK.keys().next().value);
    void (async ()=>{
      try {
        if (long) {                                            // (a whole code: the engine says what it is; the lists may hold the piece under the number it stands for)
          const body = {text:q, who:n, limit:4, save:h.selected?.() || ''}, a = await (h.MOCK ? window.SaveDemoAnyPiece?.(body) : h.request('any_piece', body));
          for (const it of [...(a?.items || []), ...(a?.outfits?.[0]?.items || [])]) { const c = String(it?.in || '').toLowerCase().replace(/^0x/, ''); if (!hx) r.codes.push(HEX8.test(c) ? c : it.id); alt.push(it.id); use.push(it.use?.id || it.id); }
          for (const y of [a?.outfits?.[0]?.look, ...(a?.person?.rows || []).map(p=>({id:p.look || p.id}))]) if (y?.id) r.looks.add(y.id);
          r.whole = !!(a?.items?.length || a?.outfits?.some(o=>!o.problem) || a?.person?.rows?.length || a?.parts?.length || a?.listed?.length);
        }
        const ask = async l => { l = [...new Set(l.filter(c=>/^[0-9a-f]{4,8}$/.test(c || '')))].slice(0, 24); return l.length ? ND().find(h, l) : null; };
        const some = f => !!f && (f.npc.size || f.face.size || f.idea.size) > 0;
        let f = await ask(r.codes); for (const l of [alt, use]) if (!some(f) && l.length) { const g = await ask(l); if (some(g)) { f = g; if (!hx) r.codes = l; } }
        Object.assign(r, f || {});
      } catch { /* nothing found then */ }
      r.wait = false; later(h);
    })();
    return r;
  }
  // does row x answer the search: its words, or the code
  const fitsQ = (x, q, C) => !q || hits(x.find, q) || !!C && ((x.k === 'npc' && C.npc.has(x.id)) || (x.k === 'face' && C.face.has(x.id)) || (x.k === 'idea' && C.idea.has(x.id)) || C.looks.has(x.l?.id) || (x.k !== 'npc' && C.looks.has(x.id)));
  // nothing found: the other character's list when it is there (the number of a man in the women's list), and for a whole code the way that always works
  function nothing(h, q, C, other = 0) {
    if (C?.wait) return NW().ui.busy(h);
    if (other) return NW().ui.empty(h, h.t('nlnNothing')) + `<div class="nln-fail"><button type="button" class="nlw-btn" id="nln-other" data-action="nlwWho" data-who="${1 - side()}">${h.face?.(1 - side()) || ''}<span>${h.esc(h.t(side() ? 'nlFemale' : 'nlMale'))} (${num(h, other)})</span></button></div>`;
    return NW().ui.empty(h, h.t('nlnNothing')) + (C?.whole && h.tipPaste ? `<div class="nln-fail">${btn(h, 'nln-putcode', 'nlwNPutCode', '', h.t('csPutOn'), 'nlw-btn')}</div>` : '');
  }

  // ---- the list of people of character n: the NPCs of the big list, our looks no NPC stands for, the street people of the players' lists
  function people(h, n) {
    const D = ND(), A = API(), P = D?.people(h); if (!P || !A) return null;
    const L = A.looks(h, n), F = h.ch?.()?.folk?.(n) || [], key = n + '|' + D.adult();
    const was = MEMO[n]; if (was && was.P === P && was.L === L && was.F === F.length && was.key === key) return was.v;
    const G = P.groups, at = g => { const i = G.indexOf(g); return i < 0 ? G.length : i; }, used = new Set(), rows = [];
    for (const p of P.people) {
      if (p.who !== n) continue;
      const l = p.look ? A.lookOf(h, n, p.look) : null; if (l) used.add(l.id);
      rows.push({k:'npc', id:p.id, key:'n' + p.id, name:p.name, group:p.group, gi:at(p.group), l, only:(p.flags & 4) ? 'face' : '', find:norm(`${p.name} ${p.also} ${p.id} ${p.look}`)});
    }
    for (const l of L) {
      if (used.has(l.id)) continue;
      const g = l.kind === 'monster' ? 'Demons & Aliens' : l.kind === 'people' ? 'Ambient Crowd' : 'Story Characters';
      rows.push({k:'look', id:l.id, key:'l' + l.id, name:l.name, group:g, gi:at(g), l, ours:true, find:norm(`${l.name} ${l.id} ${l.aka || ''}`)});
    }
    for (const y of F) if (y && y.id) rows.push({k:'folk', id:y.id, key:'f' + y.id, name:y.name || y.id, group:'Ambient Crowd', gi:at('Ambient Crowd'), y, find:norm(`${y.name} ${y.aka || ''} ${(y.codes || []).join(' ')}`)});
    rows.forEach((x, i)=>{ x.i = i; }); rows.sort((a, b)=>a.gi - b.gi || a.i - b.i);
    const count = new Map(); for (const x of rows) count.set(x.group, (count.get(x.group) || 0) + 1);
    const npcs = rows.filter(x=>x.k === 'npc').length;
    MEMO[n] = {P, L, F:F.length, key, v:{rows, count, groups:G, npcs, byKey:new Map(rows.map(x=>[x.key, x]))}};
    return MEMO[n].v;
  }
  const sure = x => x.k !== 'npc' || !!x.l;
  // the faces of character n (NPC faces)
  function faces(h, n) {
    const D = ND(), A = API(), P = D?.people(h); if (!P || !A) return null;
    const key = n + '|' + D.adult();
    const was = FMEMO[n]; if (was && was.P === P && was.key === key && was.L === A.looks(h, n)) return was.v;
    const rows = P.faces.filter(f=>f.who === n).map(f=>({k:'face', id:f.id, key:'c' + f.id, name:f.name, l:f.look ? A.lookOf(h, n, f.look) : null, find:norm(`${f.name} ${f.look} ${f.id}`)}));
    FMEMO[n] = {P, key, L:A.looks(h, n), v:{rows, byKey:new Map(rows.map(x=>[x.key, x]))}};
    return FMEMO[n].v;
  }
  // the main pieces of people's cards, asked for the cards drawn only (120 at a time), kept while the page is open
  function wantShow(h, kind, ids) {
    const need = [...new Set(ids)].filter(id=>Number.isInteger(id) && !SHOW.has(kind + ':' + id));
    for (let i = 0; i < need.length; i += 120) {
      const part = need.slice(i, i + 120); for (const id of part) SHOW.set(kind + ':' + id, null);
      ND()?.show(h, kind, part).then(m=>{ for (const id of part) SHOW.set(kind + ':' + id, m.get(id) || []); later(h); }, ()=>{ for (const id of part) SHOW.set(kind + ':' + id, []); });
    }
  }
  // one NPC, face, outfit or idea with all its pieces (kept; the engine answers once)
  function pick(h, kind, id) {
    const k = kind + ':' + id + ':' + ND()?.adult();
    if (!PICK.has(k)) { const p = ND().pick(h, kind, id); PICK.set(k, p); p.catch(()=>PICK.delete(k)); }
    return PICK.get(k);
  }
  // the clothes of a list, piece by piece, as the Look builder takes them (engine/npc_card.py)
  async function rowsOf(h, n, clothes) {
    const A = API(), list = (clothes || []).filter(k=>Array.isArray(k) && HEX8.test(String(k[0]))).slice(0, 24); if (!list.length) return [];
    let r = null; try { r = await h.npcCard?.(WK[n], list); } catch { r = null; }
    return (Array.isArray(r?.wears) ? r.wears : []).filter(x=>x && HEX8.test(x.id || '') && !A?.ADULT?.test(x.name || ''));
  }

  // ---- pictures
  function letters(name) { return String(name || '?').split(/\s+/).filter(Boolean).slice(0, 2).map(w=>w[0]).join('').toUpperCase(); }
  function face(h, n, x) {
    const A = API(), l = x.l;
    return l && A?.facePic ? A.facePic(h, n, l) : `<span class="lkb-face nln-noface"><b>${h.esc(letters(x.name))}</b></span>`;
  }
  function clothesPics(h, list, most) {
    const D = ND(); const out = [];
    for (const p of list || []) { if (out.length >= most) break; const a = D?.art(h, p[0], p[2], 'nln-pc'); if (a) out.push(a); }
    return out;
  }
  function collage(h, n, x, list) {
    const pics = clothesPics(h, list, 4), f = x ? face(h, n, x) : '';
    return `<span class="nln-pics${f ? ' has-face' : ''} k${pics.length}" aria-hidden="true">${f ? `<span class="nln-face">${f}</span>` : ''}`
      + (pics.length ? `<span class="nln-clo">${pics.join('')}</span>` : f ? '' : `<span class="nln-none">${h.icon('shirt')}</span>`) + '</span>';
  }

  // ---- what is said after a put-on: one short line (what is on, what is missing), the steps in the game once
  function placeWord(h, label) {
    const P = ND()?.parts?.(h), key = P?.places?.find(p=>p.label === label)?.key;
    return (key && window.NpcPlaces?.placeName?.(h, key)) || label;
  }
  function missing(h, labels, more) {
    const known = [...new Set(labels.filter(Boolean).map(l=>placeWord(h, l)))], k = labels.filter(l=>!l).length + (more || 0);
    const list = [...known.slice(0, 5), ...(known.length > 5 || k ? [h.tv('nlnMoreN', {n:Math.max(0, known.length - 5) + k})] : [])];
    return list.length ? h.tv('nlnMissing', {list:list.join(', ')}) : '';
  }
  function said(h, n, text) {
    const A = API(), M = A?.S?.msg; if (!A) return;
    const twice = S.twice || text.length > 110 ? '' : h.t('nlnTwice'); if (twice) S.twice = true;      // (a long line about what is missing is said alone)
    const line = [text, twice].filter(Boolean).join(' ');
    A.S.msg = M && M.n === n && M.kind === 'ok' ? {...M, text:line} : {n, kind:'ok', text:line};
    A.redraw?.();                                                                                     // (the window is closed already: the line on the figure is drawn anew)
  }
  const fail = (h, why) => { S.note = h.tv('nlnFailed', {why:why || h.t('nlnNoPieces')}); S.bad = true; };

  // ---- putting on
  async function run(h, key, fn) {
    if (S.busy || h.blocked?.()) return;
    S.busy = key; S.note = ''; S.bad = false; later(h);
    try { await fn(); } catch (e) { fail(h, h.errorText?.(e) || String(e?.message || e || '')); }
    finally { S.busy = ''; later(h); }
  }
  // how: all | face | hair (face and hair) | body (face, hair, body: no clothes) | clothes (only the clothes)
  function putPerson(h, kind, x, how) {
    return run(h, x.key + how, async ()=>{
      const A = API(), n = side(), name = x.name;
      if (x.k === 'folk') {                                           // a street person: Character Swap's own pick (face, hair and hands)
        const CH = h.ch?.(); if (!CH?.click) return fail(h, '');
        CH.click('chFolk', {dataset:{who:String(n), look:x.id}});
        NW().close(h); said(h, n, h.tv('nlnFaceHairOn', {name})); return;
      }
      const pk = x.k === 'look' ? null : await pick(h, kind, x.id);
      if (how === 'clothes' || !x.l) {
        const rows = await rowsOf(h, n, pk?.clothes); if (!rows.length) return fail(h, '');
        const T = A.standIns(h, n, rows), r = await A.take(h, n, 'clothes', {rows, name});
        if (!r?.ok) return fail(h, r?.why);
        NW().close(h);
        said(h, n, [h.tv('nlnClothesOn', {name, k:T.list.length, n:T.of}), missing(h, T.miss.map(m=>m.name || m.slot || ''))].filter(Boolean).join(' ')); return;
      }
      if (how === 'all' && !x.only) {
        const rows = pk?.clothes?.length ? await rowsOf(h, n, pk.clothes) : [], T = rows.length ? A.standIns(h, n, rows) : null;
        const r = await A.take(h, n, 'person', {look:x.l.id, name, ...(rows.length ? {rows} : {})});
        if (!r?.ok) return fail(h, r?.why);
        NW().close(h);
        const own = new Set((pk?.clothes || []).map(k=>k[0])), rest = (pk?.pieces || []).filter(p=>!own.has(p[0])), ok = rest.filter(p=>p[3] !== 'u');
        const all = rest.length + (T?.of || 0), k = ok.length + (T?.list.length || 0);
        const lost = [...rest.filter(p=>p[3] === 'u').map(p=>p[2] || ''), ...(T?.miss || []).map(m=>m.name || m.slot || '')];
        said(h, n, [!pk || k >= all ? h.tv('nlnOnAll', {name}) : h.tv('nlnOnSome', {name, k, n:all}), missing(h, lost)].filter(Boolean).join(' ')); return;
      }
      const take = how === 'hair' ? ['face', 'hair'] : how === 'body' ? ['face', 'hair', 'body'] : ['face'];
      const r = await A.take(h, n, 'person', {look:x.l.id, name, take});
      if (!r?.ok) return fail(h, r?.why);
      NW().close(h);
      said(h, n, h.tv(x.only || how === 'face' ? 'nlnFaceOn' : how === 'hair' ? 'nlnFaceHairOn' : 'nlnBodyOn', {name}));
    });
  }
  function putOutfit(h, row) {
    return run(h, 'o' + row.id, async ()=>{
      const A = API(), n = side(), pk = await pick(h, 'outfit', row.id), rows = await rowsOf(h, n, pk?.clothes);
      if (!rows.length) return fail(h, '');
      const T = A.standIns(h, n, rows), r = await A.take(h, n, 'clothes', {rows, name:row.name});
      if (!r?.ok) return fail(h, r?.why);
      NW().close(h);
      const lost = [...(pk.pieces || []).filter(p=>!rows.some(w=>w.id === p[0]) && p[3] === 'u').map(p=>p[2] || ''), ...T.miss.map(m=>m.name || m.slot || '')];
      said(h, n, [h.tv('nlnClothesOn', {name:row.name, k:T.list.length, n:Math.max(T.of, (pk.pieces || []).length)}), missing(h, lost)].filter(Boolean).join(' '));
    });
  }
  // Build from IDs (the Look builder's own window) with all the pieces of this person filled in: read at once
  function build(h, kind, x) {
    return run(h, x.key + 'b', async ()=>{
      const A = API(), pk = await pick(h, kind, x.id), codes = (pk?.pieces || []).map(p=>p[0]).filter(c=>HEX8.test(c));
      if (!codes.length || !A?.S?.ids) return fail(h, '');
      NW().close(h);
      Object.assign(A.S.ids, {text:codes.join('\n'), res:null, error:'', pick:null, anyway:{}, eyes:null, name:String(x.name || '').slice(0, 40)});
      A.action('lkbIds', {dataset:{}}, h); A.action('lkbIdsRead', {dataset:{}}, h);
    });
  }
  // Copy code: only our own codes (XO1 / XO2)
  function copy(h, kind, x) {
    return run(h, x.key + 'c', async ()=>{
      const A = API(), X = window.XOCodes, n = side(); if (!X?.make) return fail(h, h.t('nlnNoCode'));
      let code = '';
      if (x.k === 'look' || x.k === 'idea0') code = X.make(n, [], {name:x.name, look:x.l.id});
      else if (x.k === 'folk') { const v = x.y?.npc || {}; code = X.make(n, [], {name:x.name, npc:{face:v.face || [], hair:v.hair || [], body:v.body || [], outfit:[], dressed:false, crowd:x.id}}); }
      else {
        const pk = await pick(h, kind, x.id), clothes = (pk?.clothes || []).slice(0, 24), look = pk?.look && A.lookOf(h, n, pk.look) ? pk.look : '';
        if (look) code = X.make(n, kind === 'outfit' ? clothes : clothes, {name:x.name, look});
        else if (kind === 'outfit') code = X.make(n, clothes, {name:x.name});
        else { const own = new Set(clothes.map(k=>k[0])), F = (pk?.pieces || []).filter(p=>!own.has(p[0]) && HEX8.test(p[0])).slice(0, 64).map(p=>[p[0], p[1] || '44e21c90']);
          code = F.length ? X.make(n, [], {name:x.name, npc:{face:F, hair:[], body:[], outfit:clothes, dressed:clothes.length > 0}}) : X.make(n, clothes, {name:x.name}); }
      }
      if (!code) { S.note = h.t('nlnNoCode'); S.bad = true; return; }
      try { await h.copy?.(code); } catch { /* the page's own copy says nothing more */ }
      S.note = h.tv('nlnCopied', {code}); S.bad = false;
    });
  }

  // ---- the parts of the windows
  const btn = (h, id, act, data, words, cls = '', more = '') => `<button type="button" class="nln-btn${cls ? ' ' + cls : ''}" id="${h.esc(id)}" data-action="${act}" ${data}${more}>${h.esc(words)}</button>`;
  const codeBtn = (h, id, act, data, name) => `<button type="button" class="nln-code" id="${h.esc(id)}" data-action="${act}" ${data} title="${h.esc(h.t('nlnCode'))}" aria-label="${h.esc(h.t('nlnCode') + ': ' + name)}">${h.icon('copy')}</button>`;
  function noteLine(h) {
    return `<p class="nln-say${S.bad ? ' bad' : ''}" id="nln-say" role="status">${S.busy ? `<span class="nlw-spin" aria-hidden="true"></span>${h.esc(h.t('nlnWait'))}` : h.esc(S.note)}</p>`;
  }
  function loading(h, what) {
    if (ND()?.failed?.(what)) return `<div class="nln-fail">${NW().ui.empty(h, h.t('nlnLoadFail'))}${btn(h, 'nln-retry', 'nlwNRetry', `data-what="${what}"`, h.t('nlnRetry'), 'nlw-btn')}</div>`;
    return NW().ui.busy(h);
  }
  const tools = (h, n, id, q, words, count) => `<div class="nln-tools">${NW().ui.who(h, n)}${NW().ui.search(h, id, q, words)}<span class="nln-count" id="${id}-n">${h.esc(count)}</span></div>`;

  // NPCs
  function npcCard(h, n, x) {
    const e = h.esc, off = h.blocked?.() || !!S.busy, dis = off ? ' disabled' : '', k = e(x.key), data = `data-key="${k}"`, s = sure(x);
    const show = x.k === 'npc' ? SHOW.get('npc:' + x.id) || [] : [];
    const sub = x.k === 'npc' ? `#${x.id} · ${gname(h, x.group)}` : x.k === 'folk' ? h.t('nlnStreet') : `${h.t('nlnOurs')} · ${gname(h, x.group)}`;
    const has = x.l ? window.NpcParts?.has?.(x.l) || [] : [], can = x.l && API()?.faceCan?.(x.l);
    const acts = !s ? btn(h, `nln-build-${x.key}`, 'nlwNBuild', data, h.t('nlnBuild'), '', ` title="${e(h.t('nlnBuildTip'))}"${dis}`)
      : x.k === 'folk' ? ''
      : (can || x.only ? btn(h, `nln-face-${x.key}`, 'nlwNFace', data, h.t('nlnFaceOnly'), '', dis) : '')
        + (can && has.includes('hair') ? btn(h, `nln-hair-${x.key}`, 'nlwNHair', data, h.t('nlnFaceHair'), '', dis) : '')
        + (can && has.includes('body') && has.includes('clothes') ? btn(h, `nln-body-${x.key}`, 'nlwNBody', data, h.t('nlnNoClothes'), '', ` title="${e(h.t('nlnNoClothesTip'))}"${dis}`) : '');
    const tip = s ? h.t('nlnNpcHint') : h.t('nlnWear');
    return `<article class="nln-card${s ? '' : ' unk'}${S.busy.startsWith(x.key) ? ' busy' : ''}" id="nln-c-${k}"><button type="button" class="nln-hit" id="nln-put-${k}" data-action="nlwNPut" ${data} title="${e(tip)}"${dis}>`
      + `${collage(h, n, x, show)}<strong class="nln-name">${e(x.name)}</strong><small class="nln-sub">${e(sub)}</small>${s ? '' : NW().ui.unproven(h)}</button>`
      + codeBtn(h, `nln-code-${x.key}`, 'nlwNCode', data, x.name) + (acts ? `<div class="nln-acts">${acts}</div>` : '') + '</article>';
  }
  function npcsBody(A, h, n) {
    const L = people(h, n), U = S.n; if (!L) return loading(h, 'people');
    const q = U.q.trim(), C = codeOf(h, q), list = L.rows.filter(x=>(!U.group || x.group === U.group) && fitsQ(x, q, C));
    const good = list.filter(sure), unk = list.filter(x=>!sure(x)), shown = good.slice(0, U.more), unkShown = U.unk ? unk.slice(0, Math.max(STEP, U.more - good.length)) : [];
    wantShow(h, 'npc', [...shown, ...unkShown].filter(x=>x.k === 'npc').map(x=>x.id));
    const chips = [{id:'', name:h.t('nlnEveryone'), n:L.rows.length, on:!U.group}, ...L.groups.filter(g=>L.count.get(g)).map(g=>({id:g, name:gname(h, g), n:L.count.get(g), on:U.group === g}))];
    return tools(h, n, 'nl-w-nq', U.q, h.t('nlnFindNpc'), h.tv('nlnCountNpcs', {n:num(h, list.length)})) + nowStrip(h, n)
      + NW().ui.chips(h, chips, 'nlwNGroup', h.t('nlnGroups')) + NW().ui.note(h, h.t('nlnNpcHint')) + noteLine(h)
      + (list.length ? '' : nothing(h, q, C, q ? (people(h, 1 - n)?.rows || []).filter(x=>fitsQ(x, q, C)).length : 0))
      + (shown.length ? NW().ui.grid(shown.map(x=>npcCard(h, n, x)), 'nln-grid') : '') + NW().ui.more(h, 'nlwNMore', shown.length, good.length)
      + unkBox(h, 'nlwNUnk', U.unk, unk.length, h.t('nlnUnknownNote'), unkShown.map(x=>npcCard(h, n, x)), unk.length > unkShown.length ? NW().ui.more(h, 'nlwNMore', unkShown.length, unk.length) : '');
  }
  function unkBox(h, act, open, count, note, cards, more) {
    if (!count) return '';
    return `<section class="nln-unk${open ? ' open' : ''}"><button type="button" class="nln-unk-h" id="${act}" data-action="${act}" aria-expanded="${open}">${h.icon('chevron')}<span>${h.esc(h.tv('nlnUnknown', {n:num(h, count)}))}</span></button>`
      + (open ? `${NW().ui.note(h, note)}${NW().ui.grid(cards, 'nln-grid')}${more}` : '') + '</section>';
  }
  // who is on now, the way back, and a look the game took off
  function nowStrip(h, n) {
    const A = API(), CH = h.ch?.(), look = A?.S?.look?.[n], b = CH?.back?.(n), ag = CH?.againOf?.(n);
    const name = look?.face === 'npc' ? look.npc?.name || '' : look?.face ? A.lookOf(h, n, look.face)?.name || '' : b?.npc ? b.name || '' : '';
    const back = look?.face || (b && b.can && !b.on && b.npc), dis = h.blocked?.() ? ' disabled' : '';
    if (!name && !ag) return '';
    return `<div class="nln-now" id="nln-now">${name ? `<span class="nln-now-t">${h.icon('user')}<span>${h.esc(h.tv('nlnNowOn', {name}))}</span></span>` : ''}`
      + (back ? btn(h, 'nln-back', 'nlwNBack', '', h.tv('nlnBack', {who:h.who?.[n] || WK[n]}), 'nlw-btn', dis) : '')
      + (ag ? btn(h, 'nln-again', 'nlwNAgain', '', h.tv('nlnAgain', {name:ag.name}), 'nlw-btn go', ` title="${h.esc(h.t('nlnAgainNote'))}"${dis}`) : '') + '</div>';
  }

  // Outfits
  const OKEY = (n, group, q, start) => JSON.stringify([n, group || '', q, start, ND()?.adult()]);
  function page(h, n, group, q, start) {
    const k = OKEY(n, group, q, start); let P = OUT.get(k);
    if (!P) {
      P = {v:null, bad:false}; OUT.set(k, P);
      if (OUT.size > 200) for (const old of [...OUT.keys()].slice(0, 60)) OUT.delete(old);
      ND().outfits(h, {who:n, group:group || null, q, start, count:STEP}).then(r=>{ P.v = r; later(h); }, ()=>{ P.bad = true; OUT.delete(k); later(h); });
    }
    return P;
  }
  function outfits(h, n) {
    const U = S.o, q0 = U.q.trim(), C = codeOf(h, q0), q = C && !hexes(q0) ? C.wait ? null : C.codes.join(' ') || q0 : q0, all = page(h, n, '', '', 0);   // (a share code: its pieces are asked for)
    if (q === null) return {rows:[], total:null, wait:true, bad:false, base:null, all:all.v, C};
    const base = page(h, n, '', q, 0);
    const out = {rows:[], total:null, wait:false, bad:base.bad, base:base.v, all:all.v, C, q};
    const groups = U.group === MODDED ? [PICS, MODDED] : [U.group];
    for (const g of groups) {
      for (let start = 0; start < U.more; start += STEP) {
        const P = page(h, n, g, q, start);
        if (!P.v) { out.wait = true; out.bad ||= P.bad; break; }
        if (start === 0) out.total = (out.total || 0) + P.v.total;
        out.rows.push(...P.v.rows);
        if (P.v.rows.length < STEP) break;
      }
    }
    return out;
  }
  const totalOf = (h, n) => { const P = page(h, n, '', '', 0); return P.v ? P.v.total : null; };
  function outfitCard(h, n, r) {
    const e = h.esc, dis = h.blocked?.() || S.busy ? ' disabled' : '', k = r.go + r.near, data = `data-id="${r.id}"`;
    const pieces = r.n === 1 ? h.t('nlnPiece1') : h.tv('nlnPieces', {n:num(h, r.n)});
    return `<article class="nln-card nln-ocard${S.busy === 'o' + r.id ? ' busy' : ''}" id="nln-o-${r.id}"><button type="button" class="nln-hit" id="nln-oput-${r.id}" data-action="nlwNOPut" ${data} title="${e(h.t('nlnOutHint'))}"${dis}>`
      + `${collage(h, n, null, r.show)}<strong class="nln-name">${e(r.name)}</strong><small class="nln-sub">${e(gname(h, r.group === PICS ? MODDED : r.group))} · ${e(pieces)}</small>`
      + `<small class="nln-go${k < r.n ? ' part' : ''}"${r.near ? ` title="${e(h.tv('nlnNear', {n:r.near}))}"` : ''}>${e(h.tv('nlnGoOn', {k, n:r.n}))}</small></button>`
      + codeBtn(h, `nln-ocode-${r.id}`, 'nlwNOCode', data, r.name) + '</article>';
  }
  function outfitsBody(A, h, n) {
    const U = S.o, tabs = NW().ui.chips(h, [{id:'all', name:h.t('nlnTabAll'), on:U.tab !== 'faces'}, {id:'faces', name:h.t('nlnTabFaces'), on:U.tab === 'faces'}], 'nlwNTab', h.t('nlnTabs'));
    if (U.tab === 'faces') return `<div class="nln-tabs">${tabs}</div>` + facesBody(h, n);
    const O = outfits(h, n), G = (O.base?.groups || []).filter(([g])=>g !== PICS), pics = (O.base?.groups || []).find(([g])=>g === PICS)?.[1] || 0;
    const chips = [{id:'', name:h.t('nlnEverything'), n:O.base?.total ?? null, on:!U.group}, ...G.map(([g, c])=>({id:g, name:gname(h, g), n:c + (g === MODDED ? pics : 0), on:U.group === g}))];
    const count = O.total == null ? '' : h.tv('nlnCountOutfits', {n:num(h, O.total)});
    const cards = O.rows.slice(0, U.more).map(r=>outfitCard(h, n, r));
    return `<div class="nln-tabs">${tabs}</div>` + tools(h, n, 'nl-w-noq', U.q, h.t('nlnFindOutfit'), count) + NW().ui.note(h, h.t('nlnOutHint'))
      + (O.base ? NW().ui.chips(h, chips, 'nlwNOGroup', h.t('nlnGroups')) : '') + noteLine(h)
      + (cards.length ? NW().ui.grid(cards, 'nln-grid') : O.wait ? loading(h, 'all_outfits') : O.bad ? loading(h, 'all_outfits') : nothing(h, U.q.trim(), O.C && {...O.C, wait:false}, O.q ? page(h, 1 - n, '', O.q, 0).v?.total || 0 : 0))
      + (cards.length && O.wait ? NW().ui.busy(h) : NW().ui.more(h, 'nlwNOMore', cards.length, O.total || 0));
  }
  // NPC faces
  function faceCard(h, n, x) {
    const e = h.esc, dis = h.blocked?.() || S.busy ? ' disabled' : '', k = e(x.key), data = `data-key="${k}"`, s = !!x.l;
    const has = x.l ? window.NpcParts?.has?.(x.l) || [] : [];
    const acts = s ? btn(h, `nln-fface-${x.key}`, 'nlwNFFace', data, h.t('nlnFace'), '', dis) + (has.includes('hair') ? btn(h, `nln-fhair-${x.key}`, 'nlwNFHair', data, h.t('nlnFaceHair'), '', dis) : '')
      : btn(h, `nln-fbuild-${x.key}`, 'nlwNFBuild', data, h.t('nlnBuild'), '', ` title="${e(h.t('nlnBuildTip'))}"${dis}`);
    return `<article class="nln-card nln-fcard${s ? '' : ' unk'}${S.busy.startsWith(x.key) ? ' busy' : ''}" id="nln-f-${k}"><button type="button" class="nln-hit" id="nln-fput-${k}" data-action="${s ? 'nlwNFHair' : 'nlwNFBuild'}" ${data}${dis}>`
      + `<span class="nln-pics nln-bigface" aria-hidden="true">${face(h, n, x)}</span><strong class="nln-name">${e(x.name)}</strong>${s ? '' : NW().ui.unproven(h)}</button>`
      + codeBtn(h, `nln-fcode-${x.key}`, 'nlwNFCode', data, x.name) + `<div class="nln-acts">${acts}</div></article>`;
  }
  function facesBody(h, n) {
    const F = faces(h, n), U = S.f; if (!F) return loading(h, 'people');
    const q = U.q.trim(), C = codeOf(h, q), list = F.rows.filter(x=>fitsQ(x, q, C)), good = list.filter(x=>x.l), unk = list.filter(x=>!x.l);
    const shown = good.slice(0, U.more), unkShown = U.unk ? unk.slice(0, Math.max(STEP, U.more - good.length)) : [];
    return tools(h, n, 'nl-w-nfq', U.q, h.t('nlnFindFace'), h.tv('nlnCountFaces', {n:num(h, list.length)})) + NW().ui.note(h, h.t('nlnFaceHint')) + noteLine(h)
      + (list.length ? '' : nothing(h, q, C, q ? (faces(h, 1 - n)?.rows || []).filter(x=>fitsQ(x, q, C)).length : 0))
      + (shown.length ? NW().ui.grid(shown.map(x=>faceCard(h, n, x)), 'nln-grid nln-fgrid') : '') + NW().ui.more(h, 'nlwNFMore', shown.length, good.length)
      + unkBox(h, 'nlwNFUnk', U.unk, unk.length, h.t('nlnUnknownNote'), unkShown.map(x=>faceCard(h, n, x)), '');
  }
  // Wild ideas: ours first (the Look builder's own), then the list's ones that go on, the rest under "Not checked yet"
  function ideasOf(h, n) {
    const A = API(), P = ND()?.people(h), q = S.i.q.trim();
    const ours = (A?.ideas?.(h, n) || []).map((x, i)=>({k:'idea0', i, key:'i0' + i, name:x.name, l:x.l, find:norm(x.name)}));
    const more = (P?.ideas || []).filter(x=>x.who === n).map(x=>({k:'idea', id:x.id, key:'i' + x.id, name:x.name, l:x.look ? A.lookOf(h, n, x.look) : null, only:(x.flags & 4) ? 'face' : '', find:norm(x.name)}));
    const C = codeOf(h, q), f = l => l.filter(x=>fitsQ(x, q, C));
    return {ours:f(ours), good:f(more.filter(x=>x.l)), unk:f(more.filter(x=>!x.l)), wait:!P};
  }
  function ideaCard(h, n, x) {
    const e = h.esc, dis = h.blocked?.() || S.busy ? ' disabled' : '', k = e(x.key), data = `data-key="${k}"`, show = x.k === 'idea' ? SHOW.get('idea:' + x.id) || [] : [];
    return `<article class="nln-card nln-icard${x.k === 'idea' && !x.l ? ' unk' : ''}${S.busy.startsWith(x.key) ? ' busy' : ''}" id="nln-i-${k}"><button type="button" class="nln-hit" id="nln-iput-${k}" data-action="nlwNIPut" ${data}${dis}>`
      + `${collage(h, n, x, show)}<strong class="nln-name">${e(x.name)}</strong><small class="nln-sub">${e(h.t(n ? 'nlMale' : 'nlFemale'))}</small>${x.k === 'idea' && !x.l ? NW().ui.unproven(h) : ''}</button>`
      + codeBtn(h, `nln-icode-${x.key}`, 'nlwNICode', data, x.name) + '</article>';
  }
  function ideasBody(A, h, n) {
    const I = ideasOf(h, n); if (I.wait && !I.ours.length) return loading(h, 'people');
    wantShow(h, 'idea', [...I.good, ...(S.i.unk ? I.unk : [])].map(x=>x.id));
    const head = t => `<h4 class="nln-h">${h.esc(t)}</h4>`;
    return tools(h, n, 'nl-w-niq', S.i.q, h.t('nlnFindIdea'), '') + NW().ui.note(h, h.t('nlnIdeasNote')) + noteLine(h)
      + (I.ours.length ? head(h.t('nlnIdeasOurs')) + NW().ui.grid(I.ours.map(x=>ideaCard(h, n, x)), 'nln-grid') : '')
      + (I.good.length ? head(h.t('nlnIdeasMore')) + NW().ui.grid(I.good.map(x=>ideaCard(h, n, x)), 'nln-grid') : '')
      + (I.ours.length + I.good.length + I.unk.length ? '' : nothing(h, S.i.q, codeOf(h, S.i.q)))
      + unkBox(h, 'nlwNIUnk', S.i.unk, I.unk.length, h.t('nlnIdeaUnknownNote'), I.unk.map(x=>ideaCard(h, n, x)), '');
  }

  // ---- presses
  const byKey = (h, key) => people(h, side())?.byKey.get(key) || null;
  function npcAction(name, el, h) {
    const d = el?.dataset || {}, U = S.n;
    switch (name) {
      case 'nlwNGroup': U.group = d.id || ''; U.more = STEP; S.note = ''; later(h); return true;
      case 'nlwNMore': U.more += STEP; later(h); return true;
      case 'nlwNUnk': U.unk = !U.unk; later(h); return true;
      case 'nlwNPut': { const x = byKey(h, d.key); if (x) void putPerson(h, 'npc', x, sure(x) ? 'all' : 'clothes'); return true; }
      case 'nlwNFace': case 'nlwNHair': case 'nlwNBody': { const x = byKey(h, d.key); if (x?.l) void putPerson(h, 'npc', x, name === 'nlwNFace' ? 'face' : name === 'nlwNHair' ? 'hair' : 'body'); return true; }
      case 'nlwNBuild': { const x = byKey(h, d.key); if (x?.k === 'npc') void build(h, 'npc', x); return true; }
      case 'nlwNCode': { const x = byKey(h, d.key); if (x) void copy(h, 'npc', x); return true; }
      case 'nlwNBack': { const A = API(), n = side(); if (A?.S?.look?.[n]?.face) A.action('lkbPersonOff', {dataset:{}}, h); else A?.action('lkbOwn', {dataset:{}}, h); NW().close(h); return true; }
      case 'nlwNAgain': { const ag = h.ch?.()?.againOf?.(side()), l = ag && API()?.lookOf(h, side(), ag.look); if (l) void putPerson(h, 'npc', {k:'look', key:'again', id:l.id, name:l.name, l}, 'all'); return true; }
    }
    return false;
  }
  function outfitAction(name, el, h) {
    const d = el?.dataset || {}, U = S.o, n = side();
    switch (name) {
      case 'nlwNTab': U.tab = d.id === 'faces' ? 'faces' : 'all'; S.note = ''; later(h); return true;
      case 'nlwNOGroup': U.group = d.id || ''; U.more = STEP; S.note = ''; later(h); return true;
      case 'nlwNOMore': U.more += STEP; later(h); return true;
      case 'nlwNOPut': case 'nlwNOCode': { const r = outfits(h, n).rows.find(y=>String(y.id) === String(d.id)); if (!r) return true;
        if (name === 'nlwNOPut') void putOutfit(h, r); else void copy(h, 'outfit', {k:'outfit', key:'o' + r.id, id:r.id, name:r.name}); return true; }
      case 'nlwNFMore': S.f.more += STEP; later(h); return true;
      case 'nlwNFUnk': S.f.unk = !S.f.unk; later(h); return true;
      case 'nlwNFFace': case 'nlwNFHair': case 'nlwNFBuild': case 'nlwNFCode': {
        const x = faces(h, n)?.byKey.get(d.key); if (!x) return true;
        if (name === 'nlwNFCode') void copy(h, 'face', x); else if (name === 'nlwNFBuild' || !x.l) void build(h, 'face', x); else void putPerson(h, 'face', x, name === 'nlwNFFace' ? 'face' : 'hair');
        return true; }
    }
    return false;
  }
  function ideaAction(name, el, h) {
    const d = el?.dataset || {}, n = side();
    if (name === 'nlwNIUnk') { S.i.unk = !S.i.unk; later(h); return true; }
    if (name !== 'nlwNIPut' && name !== 'nlwNICode') return false;
    const I = ideasOf(h, n), x = [...I.ours, ...I.good, ...I.unk].find(y=>y.key === d.key); if (!x) return true;
    if (name === 'nlwNICode') { void copy(h, 'idea', x); return true; }
    if (x.k === 'idea0') {                                            // ours: the Look builder's own Wild idea
      const A = API(); if (S.busy || h.blocked?.()) return true;
      A.action('lkbIdea', {dataset:{i:String(x.i)}}, h); NW().close(h); said(h, n, h.tv('nlnOnAll', {name:x.name})); return true;
    }
    void putPerson(h, 'idea', x, x.l ? 'all' : 'clothes');
    return true;
  }
  const common = (name, el, h) => {
    if (name === 'nlwNPutCode') { const at = NW()?._state?.name, t = (at === 'npcs' ? S.n : at === 'ideas' ? S.i : S.o.tab === 'faces' ? S.f : S.o).q.trim(); if (t && h.tipPaste) { NW().close(h); h.tipPaste(t); } return true; }
    if (name === 'nlwNRetry') { ND()?.again?.(h, el?.dataset?.what || ''); for (const [k, P] of OUT) if (P.bad) OUT.delete(k); later(h); return true; }
    return false;
  };
  function input(el, h, field) {
    const v = String(el.value || '').slice(0, 200);
    if (el.id === 'nl-w-nq') { S.n.q = v; S.n.more = STEP; }
    else if (el.id === 'nl-w-noq') { S.o.q = v; S.o.more = STEP; }
    else if (el.id === 'nl-w-nfq') { S.f.q = v; S.f.more = STEP; }
    else if (el.id === 'nl-w-niq') { S.i.q = v; }
    else return false;
    S.h = h; clearTimeout(S.typing); S.typing = setTimeout(()=>later(h), 160); return true;      // (a whole word typed is drawn once)
  }
  const opened = fn => (h, arg) => { S.h = h; S.note = ''; S.bad = false; fn?.(arg); };

  function add() {
    const W = NW(); if (!W?.add || W._pages?.has?.('npcs')) return;
    W.add('npcs', {title:(A, h, n)=>{ const L = people(h, n); return h.tv('nlnNpcsN', {n:L ? num(h, L.rows.length) : '…'}); }, body:npcsBody, focus:'#nl-w-nq',
      action:(name, el, h)=>{ S.h = h; return npcAction(name, el, h) || common(name, el, h); }, input,
      opened:opened(arg=>{ const a = typeof arg === 'string' ? arg : ''; const P = ND()?.people(S.h); if (a && P?.groups?.includes(a)) { S.n.group = a; S.n.q = ''; } else if (a) { S.n.q = a; S.n.group = ''; } S.n.more = STEP; })});
    W.add('outfits', {title:(A, h, n)=>{ const t = totalOf(h, n); return h.tv('nlnOutfitsN', {n:t == null ? '…' : num(h, t)}); }, body:outfitsBody, focus:'#nl-w-noq',
      action:(name, el, h)=>{ S.h = h; return outfitAction(name, el, h) || common(name, el, h); }, input,
      opened:opened(arg=>{ S.o.tab = arg === 'faces' ? 'faces' : 'all'; S.o.more = STEP; S.f.more = STEP; })});
    W.add('ideas', {title:(A, h)=>h.t('nlnIdeas'), body:ideasBody, focus:'#nl-w-niq',
      action:(name, el, h)=>{ S.h = h; return ideaAction(name, el, h) || common(name, el, h); }, input, opened:opened()});
  }
  add();
  if (!NW()?._pages?.has?.('npcs') && typeof document !== 'undefined') document.addEventListener?.('DOMContentLoaded', add);   // (the frame loads after this file)
  // the numbers for the buttons NPCs (n) and Outfits (n) of the second row (ui/npc-editor.js), the same the windows' titles show: null while the lists load
  window.NpcPeople = Object.freeze({add, count:(h, n)=>{ const L = people(h, n === 1 ? 1 : 0); return L ? L.rows.length : null; }, outfits:(h, n)=>totalOf(h, n === 1 ? 1 : 0),
    open:(h, name, arg)=>NW()?.open(h, name, arg), _state:S});
})();
