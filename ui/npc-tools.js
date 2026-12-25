'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-24 Custom Build, the NPC Editor (Trial; the owner: "photocopy of him, with every tab, with every details ... whatever you press, it
// have to function"): its smaller windows, each added to the frame of ui/npc-windows.js (NpcWindows.add):
//   tattoos (arg 'npc': the NPC tattoos)   colours (all hair colours)   compare (Compare IDs, arg {id, state, card})   checks (In-game checks)
//   code (Import code, arg {text})   xml (Import XML)   mylooks (a sheet on the right)   help (?)   report (Report a test)   chrome (Chrome Hearts, a sheet)
// Nothing here writes a save or keeps a second draft: every press goes through the Look builder's own ways (LookBuilder.take / .action /
// api.step), a code through the tested reader of ui/any-piece.js (a second, quiet one), a piece of the big lists through NpcPlaces.press.
// Copy buttons give only our own XO codes (ui/xo-codes.js). Kept on this PC only: the In-game checks (localStorage), the kept looks are the
// Look builder's own (api.mine / store). Actions nlwT..., fields nl-w-t..., classes nlt-.
(() => {
  const NW = () => window.NpcWindows || null, LB = () => window.LookBuilder || null, API = () => window.LookBuilder?.api || null;
  const HEX8 = /^[0-9a-f]{8}$/, BASE = '44e21c90', WHO = ['lucia', 'jason'], MOST = 60;
  const CHECKS = 'axo.npcTools.checks.v1', MINE = 'axo.lookBuilder.mine.v1', MINE_MOST = 40;   // (MINE: the Look builder's own key of its kept looks)
  const ZONES = ['head', 'torso', 'back', 'larm', 'rarm', 'lleg', 'rleg', 'legs', 'none'];
  const VIEW = {head:'face', torso:'top', back:'back', larm:'top', rarm:'top', lleg:'legs', rleg:'legs', legs:'legs'};
  const S = {
    tat:{tab:'all', q:'', zone:'all', from:'all', pic:'all', more:MOST, nq:'', nmore:24, msg:'', lp:null, lpWait:null, cache:null},
    col:{q:'', g:'all', kind:'colour', msg:''},
    cmp:{q:'', pick:-1, more:100, msg:''},
    chk:{note:'', msg:''},
    imp:{from:'', text:'', file:'', msg:'', xml:null},
    my:{name:'', both:false, kind:'all', msg:'', ren:null, renText:'', gone:null},
    rep:{text:'', kind:'error', discord:'', details:true, see:false, msg:''},
    ch:{show:false, msg:''},
  };
  // words: ours (ui/npc-tools.locales.js, in UI_COPY), the shared ones of the NPC Editor and the Look builder's own
  const T = (h, k, v) => { const s = v ? h.tv(k, v) : h.t(k); return typeof s === 'string' && s !== k ? s : (window.NPC_TOOLS_COPY?.en?.[k] || k).replace(/\{(\w+)\}/g, (m, x)=>v && x in v ? v[x] : m); };
  const E = (h, k, v) => h.esc(T(h, k, v));
  const lw = (k, v) => { try { return API()?.w(k, v) || ''; } catch { return ''; } };
  const n0 = () => API()?.S?.n === 1 ? 1 : 0;
  const ui = () => NW()?.ui || {};
  const num = (h, v) => ui().num ? ui().num(h, v) : String(v);
  const btn = (h, id, act, label, o = {}) => `<button type="button" class="nlw-btn${o.go ? ' go' : ''}${o.cls ? ' ' + o.cls : ''}" id="${id}" data-action="${act}"${o.data || ''}${o.off ? ' disabled' : ''}${o.pressed != null ? ` aria-pressed="${!!o.pressed}"` : ''}${o.title ? ` title="${h.esc(o.title)}"` : ''}>${o.icon ? h.icon(o.icon) : ''}<span>${h.esc(label)}</span></button>`;
  const say = (h, text, kind = 'ok') => text ? `<p class="nlt-say ${kind}" role="status">${h.icon(kind === 'ok' ? 'check' : kind === 'bad' ? 'alert' : 'info')}<span>${h.esc(text)}</span></p>` : '';
  const sayMsg = (h, m) => m ? say(h, m.replace(/^!/, ''), /^!/.test(m) ? 'bad' : 'ok') : '';
  const redraw = h => NW()?.redraw(h);
  const lbAction = (h, name, data = {}) => LB()?.action?.(name, {dataset:Object.fromEntries(Object.entries(data).map(([k, v])=>[k, String(v)]))}, h);
  const take = (h, n, use, item) => LB()?.take ? Promise.resolve(LB().take(h, n, use, item)) : Promise.resolve({ok:false});
  const hex = id => '0x' + String(id || '').toUpperCase();
  // 2026-12-24 (the owner: "Everything have to be favored"): the star of a tattoo, of an NPC's set of them, of a hair colour and of a kept look, all in the
  // Look builder's one list of favourites (a tattoo and a colour have the same key as their card on the shelf); the chip that shows only these
  const favSet = () => API()?.favs?.() || new Set();
  const starOf = (h, key, name, id, act = 'nlwTFav') => API()?.starBtn?.(h, key, name, {cls:'nlt-fav', act, id}) || '';
  const favChip = (n, on) => ({id:'fav', name:'★ ' + lw('favs'), n, on});
  const flip = (el, h) => { lbAction(h, 'lkbFav', {key:String(el?.dataset?.key || '')}); redraw(h); return true; };
  const cut = (s, k) => String(s || '').slice(0, k);
  const lower = s => String(s || '').toLowerCase();
  const xo = (n, kits, o = {}) => { try { return window.XOCodes?.make?.(n, kits, o) || ''; } catch { return ''; } };
  async function copyCode(h, code, name) {
    if (!code || !/^XO\d-/.test(code)) return false;
    try { await (h.copy ? h.copy(code) : navigator.clipboard.writeText(code)); h.toast?.(T(h, 'nltCopied', {name:name || code})); return true; } catch { h.toast?.(T(h, 'nltCopyNo'), 'error'); return false; }
  }
  const store = {get:(k, d)=>{ const A = API(); if (A?.store) return A.store.get(k, d); try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
    set:(k, v)=>{ const A = API(); if (A?.store) return A.store.set(k, v); try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* full */ } }};
  const dateOf = (h, at) => { try { return new Date(at).toLocaleString(window.UI_LANGUAGES?.[h.lang?.()]?.locale || undefined, {dateStyle:'medium', timeStyle:'short'}); } catch { return ''; } };
  // a small file: read as text in the browser, nothing sent anywhere
  function fileField(h, id, accept, label) {
    return `<label class="nlw-btn nlt-file" for="${id}">${h.icon('upload')}<span>${h.esc(label)}</span><input type="file" id="${id}" accept="${accept}" class="nlt-filein"></label>`;
  }
  function onFile(root, id, fn) {
    const el = root.querySelector('#' + id); if (!el || el.dataset.nlt) return;
    el.dataset.nlt = '1';
    el.addEventListener('change', async () => { const f = el.files?.[0]; if (!f) return; if (f.size > 4e6) { fn(null, f.name, 'big'); return; } let text = ''; try { text = await f.text(); } catch { fn(null, f.name, 'read'); return; } el.value = ''; fn(text, f.name, ''); });
  }
  function download(name, text) {
    if (typeof document === 'undefined' || typeof Blob === 'undefined') return false;
    const url = URL.createObjectURL(new Blob([text], {type:'application/json'})), a = document.createElement('a');
    a.href = url; a.download = name; a.style.display = 'none'; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url), 4000);
    return true;
  }
  const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };

  // ================================================================== TATTOOS ==================================================================
  // ours: what the parlours sell each character and what they wear (the Body Editor's reading, ui/body-tattoos.js), as the Look builder lists them
  function tatList(h, n) {
    const B = window.BodyTattoos; if (!B || !h.tats) return null;
    if (!h.tats()) { void h.loadTats?.(); return null; }
    if (!B.ready(h)) return null;
    const d = h.tats().data, c = S.tat.cache, I = inksOf(h);
    if (c && c.d === d && c.n === n && c.I === I) return c.list;
    const who = d.characters?.[WHO[n]]; if (!who || who.problem) return [];
    const worn = {...who.have, ...who.otherHave}, sold = d.offer.filter(o=>o.who === WHO[n] && HEX8.test(o.id));
    const list = [...sold, ...Object.entries(who.otherHave || {}).filter(([id, x])=>x.worn && HEX8.test(id) && !sold.some(o=>o.id === id)).map(([id, x])=>({id, name:x.name}))]
      .map(o=>({o, zone:VIEW[o.zone] ? o.zone : I?.zoneOf(o.id) || 'none', worn:!!worn[o.id]?.worn, pic:!!(o.pic && o.credit), name:B.name(h, n, o.id) || o.name || hex(o.id)}))
      .filter(x=>!API()?.ADULT?.test(x.name)).sort((a, b)=>b.worn - a.worn || a.name.localeCompare(b.name));
    S.tat.cache = {d, n, I, list};
    return list;
  }
  // 2026-12-24 (the owner: "Literally get everything"): every other tattoo of the game (engine/inks.py): the ones its people wear, their other versions, some without a
  // wearer. Each is a piece like any other (a card of ui/npc-data.js, one a place): the core puts it on and takes it off; one that can't be written is not offered
  const inksOf = h => window.NpcData?.parts?.(h)?.inks || null;
  const inkName = (h, c) => c.label || (c.ink.by.length ? c.ink.by[0] + (c.ink.by.length > 1 ? ' +' + (c.ink.by.length - 1) : '') : T(h, c.ink.owner === 4 ? 'nltInkVar' : c.ink.owner === 3 ? 'nltInkNpc' : 'nltInkNone'));
  function inkList(h, n) {
    const I = inksOf(h), c = S.tat.inks; if (!I?.cards.length) return [];
    if (c && c.I === I && c.n === n && c.l === h.lang?.()) return c.list;
    const D = window.NpcData, order = {3:0, 4:1, 0:2};
    const list = I.cards.filter(x=>D.fits(x, n, false) && D.open(x, 0, n)).map(x=>({ink:x, id:x.ink.id, zone:x.ink.zone, from:x.ink.owner === 3 ? 'npc' : x.ink.owner === 4 ? 'var' : 'none', pic:x.ink.pic, name:inkName(h, x), by:x.ink.by}))
      .sort((a, b)=>order[a.ink.ink.owner] - order[b.ink.ink.owner] || (b.by.length > 0) - (a.by.length > 0) || a.name.localeCompare(b.name) || a.id.localeCompare(b.id));
    S.tat.inks = {I, n, l:h.lang?.(), list};
    return list;
  }
  const inkOn = (A, h, n, card) => (A.onNow?.(h, n).get(card.cat) || []).some(y=>y.id === card.ink.id);
  const inkArt = id => `<span class="nlt-tpic ink"><svg viewBox="0 0 160 160" aria-hidden="true"><image href="pic/j/${id}.webp" width="160" height="160"/></svg></span>`;
  const tatOn = (A, n, x) => { const L = A.S.look[n].ink; return x.worn ? !L.off.includes(x.o.id) : L.add.includes(x.o.id); };
  const tatPic = (h, o) => !o.pic && inksOf(h)?.shop.has(o.id) ? inkArt(o.id) : o.pic && o.credit && h.picBox ? `<span class="nlt-tpic">${h.picBox('t', o)}<small class="pic-by">${h.esc(o.credit)}</small></span>` : `<span class="nlt-tpic none">${h.icon('edit')}</span>`;
  // the NPCs' tattoo sets: parts of other characters (engine/look_parts.py through ui/look-parts.js), what is no make-up
  function lpOffer(h, n) {
    const L = window.LookParts; if (!L?.ensure || !h.lpHost) return null;
    if (S.tat.lp && S.tat.lp.for === h.selected()) return S.tat.lp.d?.offer?.[WHO[n]] || [];
    if (!S.tat.lpWait) { const sel = h.selected(); S.tat.lpWait = Promise.resolve(L.ensure(h.lpHost())).then(r=>{ S.tat.lp = {for:sel, d:r?.data || null}; }, ()=>{ S.tat.lp = {for:sel, d:null}; }).finally(()=>{ S.tat.lpWait = null; redraw(h); }); }
    return null;
  }
  function npcSets(h, n) {
    const all = lpOffer(h, n); if (!all) return null;
    const A = API(), by = new Map();
    for (const e of all) {
      if (!['tattoos', 'skin'].includes(e?.kind) || e.what === 'makeup' || !Array.isArray(e.kits) || !e.kits.length || !Array.isArray(e.names) || A?.ADULT?.test(e.names.join(' '))) continue;
      const name = e.names[0] || e.id, g = by.get(name) || {name, look:(e.looks || [])[0] || '', sets:[], ones:[]};
      (e.kits.length > 1 ? g.sets : g.ones).push(e); by.set(name, g);
    }
    return [...by.values()].sort((a, b)=>a.name.localeCompare(b.name));
  }
  const lpOn = (A, n, e) => (A.S.look[n].sets?.[e.kind] || []).includes(e.id);
  const zoneWord = (h, z) => T(h, 'ttZ' + (z || 'none'));
  function tatBody(A, h, n) {
    const e = h.esc, U = ui(), st = S.tat;
    const tabs = `<div class="nlw-chips nlt-tabs" role="tablist">${[['all', 'nltTatAll'], ['npc', 'nltTatNpc']].map(([k, w])=>`<button type="button" role="tab" class="nlw-chip${st.tab === k ? ' on' : ''}" id="nlt-tt-tab-${k}" data-action="nlwTTab" data-id="${k}" aria-selected="${st.tab === k}">${E(h, w)}</button>`).join('')}</div>`;
    if (st.tab === 'npc') return tabs + npcTats(A, h, n);
    const shop = tatList(h, n), list = shop && [...shop.map(x=>({...x, id:x.o.id, from:'shop', pic:x.pic || !!inksOf(h)?.shop.has(x.o.id)})), ...inkList(h, n)];
    const top = `<div class="nlt-row">${U.who(h, n)}${U.search(h, 'nl-w-tq', st.q, T(h, 'nltTatFind'))}</div>`;
    if (!list) return tabs + top + (h.tats?.()?.data?.problem ? U.empty(h, T(h, 'nltTatNone')) : U.busy(h));
    const F = favSet(), fk = x => WHO[n] + ':tt:' + x.id, inZone = (x, z) => z === 'all' || (z === 'fav' ? F.has(fk(x)) : x.zone === z);
    const q = lower(st.q).trim(), hit = x => !q || lower(x.name).includes(q) || x.id.includes(q.replace(/^0x/, '')) || lower(zoneWord(h, x.zone)).includes(q) || (x.by || []).some(b=>lower(b).includes(q));
    const found = list.filter(hit), base = found.filter(x=>st.from === 'all' || x.from === st.from), zc = z => base.filter(x=>inZone(x, z)).length;
    const chips = U.chips(h, [{id:'all', name:T(h, 'nltAll'), n:base.length, on:st.zone === 'all'}, favChip(zc('fav'), st.zone === 'fav'), ...ZONES.filter(z=>zc(z)).map(z=>({id:z, name:zoneWord(h, z), n:zc(z), on:st.zone === z}))], 'nlwTZone', T(h, 'nltAreas'))
      + (list.length > shop.length ? U.chips(h, [['all', 'nltAll'], ['shop', 'nltFromShop'], ['npc', 'nltFromNpc'], ['var', 'nltFromVar'], ['none', 'nltFromNone']].map(([k, w])=>({id:k, name:T(h, w), n:found.filter(x=>k === 'all' || x.from === k).length, on:st.from === k})).filter(x=>x.n || x.on), 'nlwTFrom', T(h, 'nltFrom')) : '');
    const z = base.filter(x=>inZone(x, st.zone)), pc = [['all', 'nltAll'], ['with', 'nltWithPic'], ['without', 'nltNoPic']].map(([k, w])=>({id:k, name:T(h, w), n:z.filter(x=>k === 'all' || (k === 'with') === x.pic).length, on:st.pic === k}));
    const L = z.filter(x=>st.pic === 'all' || (st.pic === 'with') === x.pic), off = h.blocked();
    const cards = L.slice(0, st.more).map(x=>{
      if (x.ink) { const id = x.id, on = inkOn(A, h, n, x.ink), by = x.by.length ? T(h, 'nltWornBy', {list:x.by.slice(0, 4).join(', ') + (x.by.length > 4 ? ' +' + (x.by.length - 4) : '')}) : '';
        return `<article class="nlt-card${on ? ' on' : ''}" id="nlt-tt-${id}">${x.pic ? inkArt(id) : `<span class="nlt-tpic none">${h.icon('edit')}</span>`}${starOf(h, fk(x), x.name, 'nlt-tt-fav-' + id)}<b class="nlt-name" title="${e(by || x.name)}">${e(x.name)}</b><small class="nlt-sub">${e(zoneWord(h, x.zone))} · 0x${id.toUpperCase()}</small>`
          + `<div class="nlt-acts">${btn(h, 'nlt-tt-try-' + id, 'nlwTInk', T(h, 'nltPreview'), {data:` data-id="${id}" data-try="1"`, off, icon:'eye'})}${btn(h, 'nlt-tt-on-' + id, 'nlwTInk', T(h, on ? 'nltTakeOff' : 'nltPutOn'), {data:` data-id="${id}"`, off, go:!on, pressed:on})}${btn(h, 'nlt-tt-code-' + id, 'nlwTInkCode', T(h, 'nltCopyCode'), {data:` data-id="${id}"`, icon:'copy'})}</div></article>`; }
      const on = tatOn(A, n, x), id = x.o.id;
      return `<article class="nlt-card${on ? ' on' : ''}" id="nlt-tt-${id}">${tatPic(h, x.o)}${starOf(h, fk(x), x.name, 'nlt-tt-fav-' + id)}<b class="nlt-name" title="${e(x.name)}">${e(x.name)}</b><small class="nlt-sub">${e(zoneWord(h, x.zone))}${x.worn ? ' · ' + E(h, 'nltWorn') : ''}</small>`
        + `<div class="nlt-acts">${btn(h, 'nlt-tt-try-' + id, 'nlwTTry', T(h, 'nltPreview'), {data:` data-id="${id}"`, off, icon:'eye'})}${btn(h, 'nlt-tt-on-' + id, 'nlwTTat', T(h, on ? 'nltTakeOff' : 'nltPutOn'), {data:` data-id="${id}"`, off, go:!on, pressed:on})}${btn(h, 'nlt-tt-code-' + id, 'nlwTCode', h.t('nlnCode'), {data:` data-id="${id}"`, icon:'copy'})}</div></article>`; });
    return tabs + top + sayMsg(h, st.msg) + chips + `<div class="nlt-row">${U.chips(h, pc, 'nlwTPic', T(h, 'nltPics'))}<small class="nlt-count">${E(h, 'nltTatCount', {n:num(h, L.length), all:num(h, list.length)})} <button type="button" class="tt-src" data-action="openCredit" data-kind="t" data-id="game8" title="${h.esc(h.t?.('ttG8Link') || '')}">Game8.co</button></small></div>`   // (2026-12-24: the link to their page belongs to their pictures, very small)
      + (L.length ? U.grid(cards, 'nlt-grid') + U.more(h, 'nlwTMore', Math.min(st.more, L.length), L.length) : U.empty(h, st.zone === 'fav' && !q ? lw('noneFav') : T(h, 'nltNothing')))
      + U.note(h, T(h, 'nltTatNote'));
  }
  // 2026-12-24 the game's people and the tattoos each one wears (840 of them), with their own picture
  function npcInks(A, h, n) {
    const e = h.esc, U = ui(), st = S.tat, I = inksOf(h), D = window.NpcData, off = h.blocked();
    const top = `<div class="nlt-row">${U.who(h, n)}${U.search(h, 'nl-w-tnq', st.nq, T(h, 'nltNpcFind'))}</div>`, F = favSet(), fk = g => WHO[n] + ':tset:' + g.name;
    const G = I.sets.filter(g=>g.who === n).map(g=>({...g, cards:g.cards.filter(c=>D.fits(c, n, false) && D.open(c, 0, n))})).filter(g=>g.cards.length).sort((a, b)=>a.name.localeCompare(b.name, undefined, {numeric:true}));
    const nf = G.filter(g=>F.has(fk(g))).length, q = lower(st.nq).trim(), L = G.filter(g=>!st.nfav || F.has(fk(g))).filter(g=>!q || lower(g.name).includes(q) || g.cards.some(c=>c.ink.id.includes(q.replace(/^0x/, '')))), shown = L.slice(0, st.nmore);
    st.shown = shown;
    const cards = shown.map((g, i)=>{ const on = g.cards.map(c=>inkOn(A, h, n, c)), all = on.every(Boolean), key = String(i);
      return `<article class="nlt-npc" id="nlt-tn-${i}"><header><span class="nlt-face" aria-hidden="true">${D.person?.(h, g.person, '', true) || h.face?.(n) || ''}</span><span><b>${e(g.name)}</b><small>${E(h, g.cards.length === 1 ? 'nltOneTatN' : 'nltTatsN', {n:g.cards.length})}</small></span>${starOf(h, fk(g), g.name, 'nlt-tn-fav-' + i)}</header>`
        + `<div class="nlt-ones" role="group" aria-label="${E(h, 'nltSingles')}">${g.cards.map((c, k)=>`<button type="button" class="nlt-one${on[k] ? ' on' : ''}" id="nlt-tn-${i}-${c.ink.id}" data-action="nlwTInk" data-id="${c.ink.id}" aria-pressed="${on[k]}"${off ? ' disabled' : ''} title="0x${c.ink.id.toUpperCase()}">${c.ink.pic ? inkArt(c.ink.id) : h.icon(on[k] ? 'check' : 'plus')}<span>${e(zoneWord(h, c.ink.zone))}</span></button>`).join('')}</div>`
        + `<div class="nlt-acts">${btn(h, 'nlt-tn-try-' + key, 'nlwTInkSet', T(h, 'nltPreviewSet'), {data:` data-i="${i}" data-try="1"`, off, icon:'eye'})}${btn(h, 'nlt-tn-set-' + key, 'nlwTInkSet', T(h, all ? 'nltSetTake' : 'nltSetPut'), {data:` data-i="${i}"`, off, go:!all, pressed:all})}${btn(h, 'nlt-tn-code-' + key, 'nlwTInkCode', T(h, 'nltCopyCode'), {data:` data-i="${i}"`, icon:'copy'})}</div></article>`; });
    return top + sayMsg(h, st.msg) + U.note(h, T(h, 'nltNpcNote')) + U.chips(h, [{id:'all', name:T(h, 'nltAll'), n:G.length, on:!st.nfav}, favChip(nf, !!st.nfav)], 'nlwTNFav', T(h, 'nltAreas')) + `<small class="nlt-count">${E(h, 'nltNpcCount', {n:num(h, L.length), who:T(h, n ? 'nlMale' : 'nlFemale')})}</small>`
      + (L.length ? `<div class="nlt-npcs">${cards.join('')}</div>` + U.more(h, 'nlwTNMore', Math.min(st.nmore, L.length), L.length) : U.empty(h, st.nfav && !q ? lw('noneFav') : T(h, 'nltNothing')));
  }
  // a person's tattoos: the own ones off, these on; all of them on already: off again
  function inkSet(A, h, n, g, preview) {
    const own = (tatList(h, n) || []).filter(x=>x.worn).map(x=>x.o.id), mine = own.length + (A.S.look[n].ink?.add || []).length, all = g.cards.every(c=>inkOn(A, h, n, c));
    if (all && !preview) { for (const c of g.cards) if (inkOn(A, h, n, c)) A.offCard(h, n, c); S.tat.msg = T(h, 'nltSetOff', {name:g.name}); redraw(h); return; }
    const others = [...A.onNow(h, n).values()].flat().filter(x=>x.card?.ink && !g.cards.includes(x.card));      // (another NPC's tattoos at other places: off too, it is this one's set)
    A.step(l=>{ if (mine) l.ink = {add:[], off:[...new Set([...l.ink.off, ...own])]};
      for (const x of others) if (x.src === 'pick') l.wear = l.wear.filter(k=>k[0] !== x.id); else l.off = [...new Set([...(l.off || []), x.id])];
      for (const c of g.cards) window.PartWear.put(A, h, n, l, c, c.version(0), {}); });
    S.tat.msg = T(h, mine ? 'nltSetDoneOwn' : 'nltSetDone', {name:g.name});
    if (preview) { NW().close(h); A.cam?.(VIEW[g.cards[0].ink.zone] || 'full', 'auto'); A.redraw?.(); } else redraw(h);
  }
  function npcTats(A, h, n) {
    if (inksOf(h)?.sets.length) return npcInks(A, h, n);
    const e = h.esc, U = ui(), st = S.tat, G = npcSets(h, n);
    const top = `<div class="nlt-row">${U.who(h, n)}${U.search(h, 'nl-w-tnq', st.nq, T(h, 'nltNpcFind'))}</div>`;
    if (!G) return top + U.busy(h);
    const F = favSet(), fk = g => WHO[n] + ':tset:' + g.name, nf = G.filter(g=>F.has(fk(g))).length, q = lower(st.nq).trim(), L = G.filter(g=>!st.nfav || F.has(fk(g))).filter(g=>!q || lower(g.name).includes(q) || [...g.sets, ...g.ones].some(x=>x.kits.some(k=>k.includes(q.replace(/^0x/, ''))))), off = h.blocked() || !!A.wholeOf?.(h, n);
    const shown = L.slice(0, st.nmore); S.tat.shown = shown;
    const cards = shown.map((g, i)=>{
      const l = g.look ? A.lookOf?.(h, n, g.look) : null, face = l && A.facePic ? A.facePic(h, n, l) : h.face?.(n) || '', all = [...g.sets, ...g.ones], k = new Set(all.flatMap(x=>x.kits)).size, key = String(i);
      const ones = g.ones.map(x=>{ const on = lpOn(A, n, x) || g.sets.some(s=>lpOn(A, n, s) && s.kits.includes(x.kits[0])), z = (x.zones || [])[0] || '';
        return `<button type="button" class="nlt-one${on ? ' on' : ''}" id="nlt-tn-${e(x.id)}" data-action="nlwTOne" data-id="${e(x.id)}" aria-pressed="${on}"${off ? ' disabled' : ''}>${h.icon(on ? 'check' : 'plus')}<span>${e(z ? zoneWord(h, z) : x.what === 'tattoo' ? T(h, 'nltOneTat') : T(h, 'nltMark'))}</span></button>`; }).join('');
      const onAll = all.length > 0 && all.every(x=>lpOn(A, n, x) || g.sets.some(s=>lpOn(A, n, s) && x.kits.length === 1 && s.kits.includes(x.kits[0])));
      return `<article class="nlt-npc" id="nlt-tn-${i}"><header><span class="nlt-face" aria-hidden="true">${face}</span><span><b>${e(g.name)}</b><small>${E(h, k === 1 ? 'nltOneTatN' : 'nltTatsN', {n:k})}</small></span>${starOf(h, fk(g), g.name, 'nlt-tn-fav-' + key)}</header>`
        + (ones ? `<div class="nlt-ones" role="group" aria-label="${E(h, 'nltSingles')}">${ones}</div>` : '')
        + `<div class="nlt-acts">${btn(h, 'nlt-tn-try-' + key, 'nlwTSet', T(h, 'nltPreviewSet'), {data:` data-i="${i}" data-try="1"`, off, icon:'eye'})}${btn(h, 'nlt-tn-set-' + key, 'nlwTSet', T(h, onAll ? 'nltSetOn' : 'nltSetPut'), {data:` data-i="${i}"`, off:off || onAll, go:!onAll})}${btn(h, 'nlt-tn-code-' + key, 'nlwTCode', h.t('nlnCode'), {data:` data-i="${i}"`, icon:'copy'})}</div></article>`; });
    return top + sayMsg(h, st.msg) + U.note(h, T(h, 'nltNpcNote')) + U.chips(h, [{id:'all', name:T(h, 'nltAll'), n:G.length, on:!st.nfav}, favChip(nf, !!st.nfav)], 'nlwTNFav', T(h, 'nltAreas')) + `<small class="nlt-count">${E(h, 'nltNpcCount', {n:num(h, L.length), who:T(h, n ? 'nlMale' : 'nlFemale')})}</small>`
      + (L.length ? `<div class="nlt-npcs">${cards.join('')}</div>` + U.more(h, 'nlwTNMore', Math.min(st.nmore, L.length), L.length) : U.empty(h, st.nfav && !q ? lw('noneFav') : T(h, 'nltNothing')));
  }
  // a whole set of an NPC: the own tattoos come off (as his page does, and it says so), the NPC's go on
  function npcSet(A, h, n, g, preview) {
    const list = tatList(h, n) || [], own = list.filter(x=>x.worn).map(x=>x.o.id), mine = own.length + (A.S.look[n].ink?.add || []).length, all = g.sets.length ? g.sets : g.ones;   // (2026-12-24: the ones just picked too)
    if (mine && A.step) A.step(l=>{ l.ink = {add:[], off:[...new Set([...l.ink.off, ...own])]}; });
    for (const x of all) if (!lpOn(A, n, x)) lbAction(h, 'lkbSet', {slot:x.kind, id:x.id});
    S.tat.msg = T(h, mine ? 'nltSetDoneOwn' : 'nltSetDone', {name:g.name});
    if (preview) { const z = ((all[0]?.zones) || [])[0]; NW().close(h); A.cam?.(VIEW[z] || 'full', 'auto'); A.redraw?.(); } else redraw(h);
  }
  // our code of a tattoo or of an NPC's set (XO2: it goes on with "Put everything on")
  async function tatCode(h, n, parts, name) {
    const code = window.XOCodes?.make?.(n, [], {parts, name}) || '';
    if (!code) { S.tat.msg = '!' + h.t('nlnNoCode'); redraw(h); return; }
    try { await h.copy(code); S.tat.msg = h.tv('nlnCopied', {code}); } catch { S.tat.msg = '!' + h.t('wnCopyNo'); }
    redraw(h);
  }
  async function copyInk(h, n, L, name) {
    const code = window.XOCodes?.make?.(n, L.map(c=>[c.ink.id, '44e21c90']), {name}) || '';
    if (!code) { S.tat.msg = '!' + h.t('nlnNoCode'); redraw(h); return; }
    try { await h.copy(code); S.tat.msg = h.tv('nlnCopied', {code}); } catch { S.tat.msg = '!' + h.t('wnCopyNo'); }
    redraw(h);
  }
  const tattoos = {
    title:(A, h, n)=>{ const l = tatList(h, n); return T(h, 'nltTatTitle') + (l && S.tat.tab === 'all' ? ` (${num(h, l.length + inkList(h, n).length)})` : ''); }, wide:true,
    opened:(h, arg)=>{ const a = String(arg || ''); S.tat.tab = a.startsWith('npc') ? 'npc' : 'all'; if (a.endsWith('*fav')) { if (S.tat.tab === 'npc') { S.tat.nfav = true; S.tat.nq = ''; } else { S.tat.zone = 'fav'; S.tat.q = ''; } } S.tat.msg = ''; S.tat.more = MOST; S.tat.nmore = 24; },
    body:(A, h, n)=>tatBody(A, h, n),
    action(name, el, h) {
      const A = API(), d = el?.dataset || {}, n = n0(); if (!A) return false;
      switch (name) {
        case 'nlwTTab': S.tat.tab = d.id === 'npc' ? 'npc' : 'all'; S.tat.msg = ''; redraw(h); return true;
        case 'nlwTZone': S.tat.zone = String(d.id || 'all'); S.tat.more = MOST; redraw(h); return true;
        case 'nlwTFrom': S.tat.from = ['shop', 'npc', 'var', 'none'].includes(d.id) ? d.id : 'all'; S.tat.more = MOST; redraw(h); return true;
        case 'nlwTInk': {
          const c = window.NpcData.parts(h)?.byCode.get(String(d.id || '')); if (!c?.ink || h.blocked()) return true;
          const on = inkOn(A, h, n, c), show = d.try === '1';
          if (!show || !on) { if (on) A.offCard(h, n, c); else void A.putCard(h, n, c); }
          S.tat.msg = T(h, show || !on ? 'nltTatIsOn' : 'nltTatIsOff', {name:inkName(h, c)});
          if (show) { NW().close(h); A.cam?.(VIEW[c.ink.zone] || 'full', 'auto'); A.redraw?.(); } else redraw(h);
          return true; }
        case 'nlwTInkSet': { const g = S.tat.shown?.[Number(d.i)]; if (g?.cards && !h.blocked()) inkSet(A, h, n, g, d.try === '1'); return true; }
        case 'nlwTInkCode': {
          const g = d.i !== undefined ? S.tat.shown?.[Number(d.i)] : null, c = g ? null : window.NpcData.parts(h)?.byCode.get(String(d.id || '')), L = g?.cards || (c?.ink ? [c] : []);
          if (L.length) void copyInk(h, n, L, g ? g.name : inkName(h, c)); return true; }
        case 'nlwTPic': S.tat.pic = ['with', 'without'].includes(d.id) ? d.id : 'all'; S.tat.more = MOST; redraw(h); return true;
        case 'nlwTFav': return flip(el, h);
        case 'nlwTNFav': S.tat.nfav = d.id === 'fav'; S.tat.nmore = 24; redraw(h); return true;
        case 'nlwTMore': S.tat.more += MOST; redraw(h); return true;
        case 'nlwTNMore': S.tat.nmore += 24; redraw(h); return true;
        case 'nlwTTat': case 'nlwTTry': {
          const x = (tatList(h, n) || []).find(y=>y.o.id === d.id); if (!x || h.blocked()) return true;
          if (name === 'nlwTTat' || !tatOn(A, n, x)) lbAction(h, 'lkbTat', {id:x.o.id});
          S.tat.msg = T(h, tatOn(A, n, x) ? 'nltTatIsOn' : 'nltTatIsOff', {name:x.name});
          if (name === 'nlwTTry') { NW().close(h); A.cam?.(VIEW[x.zone] || 'full', 'auto'); A.redraw?.(); } else redraw(h);
          return true; }
        case 'nlwTCode': {
          if (d.i !== undefined) { const g = S.tat.shown?.[Number(d.i)]; if (g) void tatCode(h, n, (g.sets.length ? g.sets : g.ones).map(x=>({how:'lp', kind:x.kind, id:x.id})), g.name); return true; }
          const x = (tatList(h, n) || []).find(y=>y.o.id === d.id); if (x) void tatCode(h, n, [{how:'ink', kind:'tattoos', id:x.o.id}], x.name); return true; }
        case 'nlwTOne': { const e = (lpOffer(h, n) || []).find(y=>y.id === d.id); if (e && !h.blocked()) lbAction(h, 'lkbSet', {slot:e.kind, id:e.id}); S.tat.msg = ''; redraw(h); return true; }
        case 'nlwTSet': { const g = S.tat.shown?.[Number(d.i)]; if (g && !h.blocked()) npcSet(A, h, n, g, d.try === '1'); return true; }
      }
      return false;
    },
    input(el, h) {
      if (el.id === 'nl-w-tq') { S.tat.q = cut(el.value, 80); S.tat.more = MOST; redraw(h); return true; }
      if (el.id === 'nl-w-tnq') { S.tat.nq = cut(el.value, 80); S.tat.nmore = 24; redraw(h); return true; }
      return false;
    },
  };

  // ================================================================== HAIR COLOURS ==================================================================
  const GROUPS = [['black', /black|jet|raven|ebony|onyx|ink/], ['brown', /brown|chestnut|chocolate|brunette|mocha|coffee|espresso|cocoa|hazel|walnut|umber/], ['blonde', /blond|golden|honey|sand|caramel|butter|wheat|straw/],
    ['grey', /platinum|grey|gray|silver|white|ash|pearl|snow|salt/], ['red', /red|copper|ginger|auburn|orange|strawberry|crimson|cherry|rust|burgundy|wine|mahogany/], ['pink', /pink|purple|violet|magenta|lilac|lavender|rose|plum|fuchsia/],
    ['blue', /blue|green|teal|turquoise|mint|aqua|navy|cyan|emerald|lime/]];
  const TWO = /ombr|balayage|highlight|two.?tone|tips|roots|dip.?dye|streak|split/;
  function hueGroup(c) {
    const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(c || ''); if (!m) return 'unnamed';
    const [r, g, b] = m.slice(1).map(x=>parseInt(x, 16) / 255), mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, s = mx === mn ? 0 : (mx - mn) / (1 - Math.abs(2 * l - 1));
    if (l < .14) return 'black'; if (s < .15) return l > .6 ? 'grey' : l < .3 ? 'black' : 'brown';
    let hh = mx === r ? ((g - b) / (mx - mn)) % 6 : mx === g ? (b - r) / (mx - mn) + 2 : (r - g) / (mx - mn) + 4; hh = (hh * 60 + 360) % 360;
    if (hh < 20 || hh >= 330) return l > .55 ? 'pink' : 'red'; if (hh < 45) return l > .55 ? 'blonde' : 'brown'; if (hh < 70) return 'blonde'; if (hh < 250) return 'blue'; return 'pink';
  }
  const GROUP_KEYS = ['black', 'brown', 'blonde', 'grey', 'red', 'pink', 'blue', 'two', 'unnamed'];
  function colourList(h, n, kind) {
    const b = h.barber?.(); if (!b) { void h.loadBarber?.(); return null; }
    const A = API(), sw = b.data?.swatches || {}, seen = new Set(), out = [];
    const offer = k => (b.data?.offer?.[WHO[k]]?.[kind] || []).filter(o=>o && HEX8.test(o.id) && !A?.ADULT?.test(o.name || ''));
    const put = (o, can) => { if (seen.has(o.id)) return; seen.add(o.id); const s = (sw[o.id] || []).filter(c=>/^#[0-9a-f]{6}$/i.test(c || '')), nm = lower(o.name);
      const named = !!o.name && !/^[0-9a-f]{8}$/i.test(o.name), two = s.length > 1 && s[0].toLowerCase() !== s[1].toLowerCase(), g = !named ? 'unnamed' : TWO.test(nm) ? 'two' : (GROUPS.find(([, re])=>re.test(nm)) || [hueGroup(s[0])])[0];
      out.push({id:o.id, name:named ? o.name : hex(o.id), dot:s.length > 1 ? `linear-gradient(135deg,${s[0]} 50%,${s[1]} 50%)` : s[0] || '#777', g, can, two:two && TWO.test(nm)}); };
    offer(n).forEach(o=>put(o, true)); offer(1 - n).forEach(o=>put(o, false));
    return out;
  }
  function colBody(A, h, n) {
    const U = ui(), st = S.col, e = h.esc, kinds = n === 1 ? ['colour', 'beardColour'] : ['colour']; if (!kinds.includes(st.kind)) st.kind = 'colour';
    const list = colourList(h, n, st.kind);
    const tabs = kinds.length > 1 ? `<div class="nlw-chips nlt-tabs" role="tablist">${kinds.map(k=>`<button type="button" role="tab" class="nlw-chip${st.kind === k ? ' on' : ''}" id="nlt-col-k-${k}" data-action="nlwTColKind" data-id="${k}" aria-selected="${st.kind === k}">${e(lw(k === 'colour' ? 'hairColour' : 'beardColour') || k)}</button>`).join('')}</div>` : '';
    if (!list) return tabs + U.busy(h);
    const cur = A.S.look[n].hair?.[st.kind] || '', whole = !!A.wholeOf?.(h, n), off = h.blocked() || whole;
    const q = lower(st.q).trim(), base = list.filter(c=>!q || lower(c.name).includes(q) || c.id.includes(q.replace(/^0x/, '')));
    const F = favSet(), fk = c => WHO[n] + ':tone:' + c.id;
    const chips = U.chips(h, [{id:'all', name:T(h, 'nltAll'), n:base.length, on:st.g === 'all'}, favChip(base.filter(c=>F.has(fk(c))).length, st.g === 'fav'), ...GROUP_KEYS.filter(g=>base.some(c=>c.g === g)).map(g=>({id:g, name:T(h, 'nltG_' + g), n:base.filter(c=>c.g === g).length, on:st.g === g}))], 'nlwTColG', T(h, 'nltGroups'));
    const L = base.filter(c=>st.g === 'all' || (st.g === 'fav' ? F.has(fk(c)) : c.g === st.g)).sort((a, b)=>b.can - a.can);
    const tile = c => `<div class="nlt-cell"><button type="button" class="nlt-col${cur === c.id ? ' on' : ''}${c.can ? '' : ' no'}" id="nlt-col-${c.id}" data-action="nlwTCol" data-id="${c.id}" aria-pressed="${cur === c.id}"${off || !c.can ? ' disabled' : ''} title="${e(c.can ? c.name : c.name + ' · ' + T(h, 'nltColOther', {who:T(h, n ? 'nlFemale' : 'nlMale')}))}"><i style="background:${c.dot}"></i><b>${e(c.name)}</b>${c.two ? `<small>${E(h, 'nltTwoTone')}</small>` : ''}${c.can ? '' : `<small class="nlt-no">${E(h, 'nltColOther', {who:T(h, n ? 'nlFemale' : 'nlMale')})}</small>`}</button>${starOf(h, fk(c), c.name, 'nlt-col-fav-' + c.id)}</div>`;
    const now = list.find(c=>c.id === cur);
    return tabs + U.note(h, T(h, 'nltColNote')) + U.search(h, 'nl-w-tcq', st.q, T(h, 'nltColFind')) + chips
      + (whole ? say(h, T(h, 'nltColWhole'), 'warn') : say(h, st.msg, st.msg === T(h, 'nltColWait') ? 'warn' : 'ok'))
      + `<p class="nlt-count" role="status">${h.esc(now ? T(h, 'nltColNow', {name:now.name}) : T(h, 'nltColMine'))}</p>`
      + (L.length ? `<div class="nlt-cols">${L.map(tile).join('')}</div>` : U.empty(h, st.g === 'fav' && !q ? lw('noneFav') : T(h, 'nltNothing')))
      + `<small class="nlt-count">${E(h, 'nltColCount', {n:num(h, L.length), all:num(h, list.length)})}</small>`;
  }
  const colours = {
    title:(A, h)=>T(h, 'nltColTitle'), side:true,
    opened:(h, arg)=>{ S.col.msg = ''; S.col.kind = arg === 'beard' || arg === 'beardColour' ? 'beardColour' : 'colour'; },
    body:(A, h, n)=>colBody(A, h, n),
    foot:(A, h, n)=>`<div class="nlt-foot">${btn(h, 'nlt-col-mine', 'nlwTCol', T(h, 'nltColKeep'), {data:' data-id=""', off:h.blocked() || !A.S.look[n].hair?.[S.col.kind]})}${btn(h, 'nlt-col-done', 'nlwClose', T(h, 'nltDone'), {go:true})}</div>`,
    action(name, el, h) {
      const A = API(), d = el?.dataset || {}, n = n0(); if (!A) return false;
      if (name === 'nlwTColKind') { S.col.kind = d.id === 'beardColour' ? 'beardColour' : 'colour'; S.col.msg = ''; redraw(h); return true; }
      if (name === 'nlwTColG') { S.col.g = d.id === 'fav' || GROUP_KEYS.includes(d.id) ? d.id : 'all'; redraw(h); return true; }
      if (name === 'nlwTFav') return flip(el, h);
      if (name === 'nlwTCol') {
        const id = String(d.id || ''), c = id ? (colourList(h, n, S.col.kind) || []).find(x=>x.id === id) : null; if (id && !c?.can) return true;
        lbAction(h, 'lkbColour', {kind:S.col.kind, id});
        const got = A.S.look[n].hair?.[S.col.kind] || '';
        S.col.msg = got !== id ? T(h, 'nltColWait') : id ? T(h, 'nltColIsOn', {name:c.name}) : T(h, 'nltColMine');
        redraw(h); return true; }
      return false;
    },
    input(el, h) { if (el.id === 'nl-w-tcq') { S.col.q = cut(el.value, 60); redraw(h); return true; } return false; },
  };

  // ================================================================== COMPARE IDS ==================================================================
  const HOW_WORD = {g:'nltHowG', f:'nltHowF', p:'nltHowP', s:'nltHowS', c:'nltHowC', u:'nltHowU'};
  function cardOf(h, arg) {
    if (arg?.card?.codes) return arg.card;
    const id = lower(arg?.id), P = window.NpcData?.parts?.(h);
    const c = P?.at?.(id, lower(arg?.state || BASE))?.card || null; if (c || !HEX8.test(id)) return c;      // (a code can stand in two cards: its state says which)
    // not in the big lists: the colours of its own card in the Look builder (the shop's and the NPCs' pieces it knows)
    const A = API(), n = n0(), x = A?.C?.(h, n)?.map?.get(id); if (!x?.t?.v?.length) return null;
    return {i:-1, name:A.full ? A.full(A.about(h, n, id)) : x.t.name || hex(id), label:'', model:'', codes:x.t.v.filter(v=>HEX8.test(v.id)).map(v=>({id:v.id, state:v.state || BASE, tone:'', how:A.canV?.(v) ? 'g' : 'u', ref:''})), own:true};
  }
  function cmpBody(A, h, n, arg) {
    const U = ui(), e = h.esc, st = S.cmp;
    if (!arg?.id) {      // opened without a piece: what is worn, pick one
      const W = (A.worn?.(h, n)?.all || []).filter(x=>HEX8.test(x.id));
      return U.note(h, T(h, 'nltCmpPick')) + (W.length ? `<div class="nlt-list">${W.map(x=>{ const a = A.about?.(h, n, x.id), nm = a && A.full ? A.full(a) : hex(x.id);
        return `<button type="button" class="nlt-li" id="nlt-cmpw-${x.id}" data-action="nlwTCmpOf" data-id="${x.id}" data-state="${e(x.state || BASE)}"><b>${e(nm)}</b><code>${x.id} / ${e(x.state || BASE)}</code></button>`; }).join('')}</div>` : U.empty(h, T(h, 'nltCmpNone')));
    }
    const card = cardOf(h, arg), id = lower(arg.id), state = lower(arg.state || BASE);
    if (!card) { const P = window.NpcData?.parts?.(h); if (!P && window.NpcData && !window.NpcData.failed?.('parts') && (!h.MOCK || window.NpcDemo)) return U.busy(h);
      const a = A.about?.(h, n, id), nm = a && A.full ? A.full(a) : '';
      return `<div class="nlt-cmp"><div class="nlt-cmpbox"><small>${E(h, 'nltCmpWear')}</small>${nm ? `<b>${e(nm)}</b>` : ''}<code>${e(id)} / ${e(state)}</code></div></div>` + say(h, T(h, 'nltCmpNoCard', {id}), 'info') + btn(h, 'nlt-cmp-back', 'nlwTCmpOf', T(h, 'nltCmpOther'), {data:' data-id=""'}); }
    const q = lower(st.q).trim(), codes = card.codes.map((c, i)=>({...c, i})).filter(c=>!q || c.id.includes(q) || lower(c.state).includes(q) || lower(c.name).includes(q) || lower(T(h, HOW_WORD[c.how] || 'nltHowU')).includes(q));
    const mine = card.codes.find(c=>c.id === id && (c.state || BASE) === state) || card.codes.find(c=>c.id === id), pick = card.codes[st.pick] || null, src = c => c.name && (window.NpcData?.adult?.() || !A.ADULT?.test?.(c.name)) ? c.name : T(h, HOW_WORD[c.how] || 'nltHowU');      // (its name in the game, where it has one)
    const box = (head, c, more) => `<div class="nlt-cmpbox"><small>${E(h, head)}</small>${c ? `<code>${e(c.id)} / ${e(c.state || BASE)}</code><span class="nlt-how ${c.how}">${e(src(c))}</span>` : `<em>${E(h, 'nltCmpChoose')}</em>`}${more || ''}</div>`;
    const off = h.blocked() || !pick || pick.how === 'u', at = card.codes.indexOf(mine);
    return `<p class="nlt-count">${e([card.name || card.label, T(h, 'nltCmpIds', {n:num(h, card.codes.length)})].filter(Boolean).join(' · '))}</p>`
      + U.search(h, 'nl-w-tmq', st.q, T(h, 'nltCmpFind'))
      + `<div class="nlt-cmp">${box('nltCmpWear', mine || {id, state, how:'u'})}${box('nltCmpCand', pick, pick ? btn(h, 'nlt-cmp-use', 'nlwTCmpUse', T(h, 'nltCmpUse'), {go:true, off}) + (pick.how === 'u' ? say(h, T(h, 'nlUnprovenTip'), 'warn') : '') : '')}</div>`
      + sayMsg(h, st.msg)
      + `<small class="nlt-count">${E(h, 'nltCmpShown', {n:num(h, codes.length), k:num(h, Math.min(st.more, codes.length))})}</small>`
      + `<div class="nlt-list" role="listbox" aria-label="${E(h, 'nltCmpTitle')}">${codes.slice(0, st.more).map(c=>`<button type="button" role="option" class="nlt-li${c.i === st.pick ? ' on' : ''}${c.i === at ? ' me' : ''}" id="nlt-cmp-${c.i}" data-action="nlwTCmpPick" data-i="${c.i}" aria-selected="${c.i === st.pick}"><code>${e(c.id)} / ${e(c.state || BASE)}</code><span class="nlt-how ${c.how}">${e(src(c))}</span>${c.i === at ? `<small>${E(h, 'nltCmpWearing')}</small>` : ''}</button>`).join('')}</div>`
      + U.more(h, 'nlwTCmpMore', Math.min(st.more, codes.length), codes.length);
  }
  const compare = {
    title:(A, h)=>T(h, 'nltCmpTitle'),
    opened:()=>{ S.cmp = {q:'', pick:-1, more:100, msg:''}; },
    body:(A, h, n, arg)=>cmpBody(A, h, n, arg),
    action(name, el, h, arg) {
      const A = API(), d = el?.dataset || {}, n = n0(); if (!A) return false;
      if (name === 'nlwTCmpOf') { NW().set(d.id ? {id:d.id, state:d.state || BASE} : null); S.cmp = {q:'', pick:-1, more:100, msg:''}; redraw(h); return true; }
      if (name === 'nlwTCmpPick') { S.cmp.pick = Number(d.i); S.cmp.msg = ''; redraw(h); return true; }
      if (name === 'nlwTCmpMore') { S.cmp.more += 100; redraw(h); return true; }
      if (name === 'nlwTCmpUse') {
        const card = cardOf(h, arg), c = card?.codes?.[S.cmp.pick]; if (!c || c.how === 'u' || h.blocked()) return true;
        const P = window.NpcPlaces?.press && !card.own ? window.NpcPlaces.press(h, n, card, S.cmp.pick) : c.how === 'g' ? take(h, n, 'piece', {id:c.id, state:c.state || BASE, name:card.name}) : take(h, n, 'piece', {id:c.ref || c.id, state:BASE, name:card.name});
        Promise.resolve(P).then(r=>{ S.cmp.msg = r?.ok === false ? '!' + (r.why || T(h, 'nltFail')) : T(h, 'nltCmpDone', {id:c.id}); if (r?.ok !== false) NW().set({...arg, id:c.id, state:c.state || BASE}); redraw(h); }, ()=>{ S.cmp.msg = '!' + T(h, 'nltFail'); redraw(h); });
        return true; }
      return false;
    },
    input(el, h) { if (el.id === 'nl-w-tmq') { S.cmp.q = cut(el.value, 40); redraw(h); return true; } return false; },
  };

  // ================================================================== IN-GAME CHECKS ==================================================================
  const RESULTS = [['ok', 'nltChkOk', 'check'], ['part', 'nltChkPart', 'info'], ['bad', 'nltChkBad', 'alert']];
  const checksAll = () => (store.get(CHECKS, []) || []).filter(x=>x && (x.who === 0 || x.who === 1) && RESULTS.some(r=>r[0] === x.result) && x.look && typeof x.look === 'object').slice(0, 100);
  const lookCode = (n, look, name) => xo(n, (look.wear || []).filter(k=>Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1])).slice(0, 24), {name:cut(name, 30), look:typeof look.face === 'string' && look.face !== 'npc' ? look.face : ''});
  function chkBody(A, h, n) {
    const U = ui(), e = h.esc, L = checksAll(), look = A.S.look[n], empty = !(A.rows?.(h, n) || []).length && !look.off?.length, off = h.blocked();
    return U.note(h, T(h, 'nltChkNote')) + `<label class="nlt-lab" for="nl-w-tchk">${E(h, 'nltChkNoteLab')}</label><input type="text" id="nl-w-tchk" class="nlt-in" maxlength="200" autocomplete="off" value="${e(S.chk.note)}" placeholder="${E(h, 'nltChkPh')}">`
      + `<div class="nlt-acts">${RESULTS.map(([k, w, ic])=>btn(h, 'nlt-chk-' + k, 'nlwTChk', T(h, w), {data:` data-r="${k}"`, icon:ic, cls:'nlt-r-' + k, off:empty})).join('')}</div>${empty ? U.note(h, T(h, 'nltChkEmpty')) : ''}`
      + say(h, S.chk.msg)
      + (L.length ? `<div class="nlt-chks">${L.map(x=>{ const r = RESULTS.find(y=>y[0] === x.result);
        return `<article class="nlt-chk nlt-r-${x.result}" id="nlt-chk-${x.at}"><header><span class="nlt-badge">${h.icon(r[2])}${E(h, r[1])}</span><small>${e(T(h, x.who ? 'nlMale' : 'nlFemale'))} · ${e(dateOf(h, x.at))}</small></header>${x.note ? `<p>${e(x.note)}</p>` : ''}<small class="nlt-sub">${e(A.summary ? A.summary(x.look) : '')}</small>`
          + `<div class="nlt-acts">${btn(h, 'nlt-chk-back-' + x.at, 'nlwTChkBack', T(h, 'nltChkBack'), {data:` data-at="${x.at}"`, off, icon:'undo'})}${x.code ? btn(h, 'nlt-chk-code-' + x.at, 'nlwTChkCode', T(h, 'nltCopyCode'), {data:` data-at="${x.at}"`, icon:'copy'}) : ''}${btn(h, 'nlt-chk-del-' + x.at, 'nlwTChkDel', T(h, 'nltDelete'), {data:` data-at="${x.at}"`, icon:'x'})}</div></article>`; }).join('')}</div>` : U.empty(h, T(h, 'nltChkNone')));
  }
  // a look kept back as it was: the draft's own step (one Undo), the same fields the Look builder keeps with a kept look
  function lookBack(A, h, n, v) {
    if (!A.step || !v) return false;
    const ok = k => Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1]), arr = (x, f) => (Array.isArray(x) ? x : []).filter(f);
    A.step(l=>{ l.face = typeof v.face === 'string' ? v.face : ''; l.dressed = !!v.dressed; l.npc = l.face === 'npc' && v.npc && typeof v.npc === 'object' ? JSON.parse(JSON.stringify(v.npc)) : null; if (l.face === 'npc' && !l.npc) l.face = '';
      l.hair = v.hair && typeof v.hair === 'object' ? JSON.parse(JSON.stringify(v.hair)) : {}; l.parts = {};
      l.sets = {tattoos:arr(v.sets?.tattoos, x=>typeof x === 'string'), skin:arr(v.sets?.skin, x=>typeof x === 'string'), nails:arr(v.sets?.nails, x=>typeof x === 'string').slice(0, 1)};
      l.ink = {add:arr(v.ink?.add, x=>HEX8.test(x)), off:arr(v.ink?.off, x=>HEX8.test(x))}; l.wear = arr(v.wear, ok).slice(0, 60); l.off = arr(v.off, x=>HEX8.test(x)); l.bare = 'bare' in v ? !!v.bare : l.wear.length > 0;
      l.eyes = typeof v.eyes === 'string' ? cut(v.eyes, 40) : ''; l.cos = {on:arr(v.cos?.on, x=>HEX8.test(x)), off:arr(v.cos?.off, x=>HEX8.test(x))}; l.ani = arr(v.ani, x=>typeof x === 'string' && x.length < 80); l.skin = typeof v.skin === 'boolean' ? v.skin : null; { const K = A.cleanSkin?.(v.skinKits); if (K) l.skinKits = K; else delete l.skinKits; } A.cleanPerson?.(l, v);
      l.take = l.face && l.face !== 'npc' && Array.isArray(v.take) && v.take.length ? v.take.filter(p=>['face', 'hair', 'body', 'clothes'].includes(p)) : null; });
    A.ticks?.(h, n);
    return true;
  }
  const checks = {
    title:(A, h)=>T(h, 'nltChkTitle'), focus:'#nl-w-tchk',
    opened:()=>{ S.chk.msg = ''; },
    body:(A, h, n)=>chkBody(A, h, n),
    action(name, el, h) {
      const A = API(), d = el?.dataset || {}, n = n0(); if (!A) return false;
      if (name === 'nlwTChk') {
        const r = RESULTS.find(x=>x[0] === d.r); if (!r) return true;
        const look = JSON.parse(JSON.stringify(A.S.look[n])), note = cut(h.find?.('#nl-w-tchk')?.value ?? S.chk.note, 200).replace(/[\u0000-\u001f<>]/g, ' ').trim(), at = Date.now();
        const L = checksAll(); L.unshift({at, who:n, result:r[0], note, look, code:lookCode(n, look, note || T(h, r[1]))}); store.set(CHECKS, L.slice(0, 100));
        S.chk.note = ''; S.chk.msg = T(h, 'nltChkSaved'); redraw(h); return true; }
      const x = checksAll().find(y=>String(y.at) === String(d.at));
      if (name === 'nlwTChkDel') { store.set(CHECKS, checksAll().filter(y=>String(y.at) !== String(d.at))); S.chk.msg = ''; redraw(h); return true; }
      if (name === 'nlwTChkCode') { if (x) void copyCode(h, x.code, x.note || T(h, 'nltChkTitle')); return true; }
      if (name === 'nlwTChkBack') {
        if (!x || h.blocked()) return true;
        if (x.who !== n) lbAction(h, 'lkbWho', {who:x.who});
        lookBack(A, h, x.who, x.look); S.chk.msg = T(h, 'nltChkIsBack'); NW().close(h); A.redraw?.(); return true; }
      return false;
    },
    input(el) { if (el.id === 'nl-w-tchk') { S.chk.note = cut(el.value, 200); return true; } return false; },
    key(ev, h) { if (ev.key === 'Enter' && ev.target?.id === 'nl-w-tchk' && S.chk.note.trim()) { ev.preventDefault?.(); checks.action('nlwTChk', {dataset:{r:'ok'}}, h); return true; } return false; },
  };

  // ================================================================== IMPORT CODE / IMPORT XML ==================================================================
  // the tested reader of ui/any-piece.js, a second one that only reads what is put in this window (quiet: no clipboard watch). Its cards and buttons
  // are its own; their clicks come back here (nlwTap) and go to it; its ids get our prefix so they never meet the bar's on the page
  let IMP = null, impH = null;
  function reader(h) {
    impH = h;
    if (IMP || typeof window.AnyPiece !== 'function') return IMP;
    const H = () => impH, at = k => (...a) => window.LookBuilder?.at?.[k]?.(H(), ...a);
    const ctx = {esc:s=>H().esc(s), icon:(...a)=>H().icon(...a), t:k=>H().t(k), tv:(k, v)=>H().tv(k, v), render:()=>redraw(H()), request:(...a)=>H().request(...a), blocked:()=>H().blocked(), toast:(...a)=>H().toast?.(...a),
      get MOCK() { return H().MOCK; }, lang:()=>H().lang?.() || 'en', get who() { return H().who; }, face:n=>H().face?.(n) || '', errorText:e=>H().errorText?.(e) || String(e?.code || 'failed'),
      file:()=>H().selected?.() || '', find:sel=>H().find?.(String(sel).replace(/#ap-/g, '#nlt-ap-')), picBox:(...a)=>H().picBox?.(...a) || '', credit:'', open:()=>{}, shown:()=>true, side:()=>n0(), quiet:true,
      wear:(n, use, item)=>take(H(), n, use, item), parts:(n, rows)=>take(H(), n, 'parts', {rows}), wearSet:(n, set)=>take(H(), n, 'set', set), person:(n, look, o)=>take(H(), n, 'person', {...o, look}),
      bodyCode:text=>{ const B = window.BodyCode, r = B?.takes?.(text) ? B.read(text, H().ch?.()?.body?.table?.() || []) : null; return r && !r.error ? {...r, n:B.count(r.shape)} : null; },
      partName:(n, x)=>at('partName')(n, x) || '', partPic:(n, x, ico)=>at('partPic')(n, x, ico) || '', hasLook:(n, id)=>!!at('hasLook')(n, id), lookOwn:(n, id)=>at('own')(n, id) || null,
      pic:(n, id, ico)=>at('pic')(n, id, ico) || '', facePic:(n, id)=>at('facePic')(n, id) || '', keep:()=>H().t('generate'), worked:(code, set)=>!!at('worked')(code, set), costume:(n, id)=>!!at('costume')(n, id)};
    IMP = window.AnyPiece(ctx);
    return IMP;
  }
  const ours = html => String(html || '').replace(/data-action="(ap[A-Z]\w*)"/g, 'data-action="nlwTap" data-ap="$1"').replace(/(\s(?:id|for|aria-labelledby|aria-controls)=")ap-/g, '$1nlt-ap-');
  // an outfit file of the game (xml, meta): read tolerantly; every 8-digit code (0x... too), every number of a hash and every model name in it
  function readXml(text) {
    const raw = String(text || '').slice(0, 2e6); let flat = raw;
    try { if (typeof DOMParser === 'function') { const doc = new DOMParser().parseFromString(raw, 'application/xml'); if (!doc.querySelector('parsererror')) { const bits = []; const walk = el => { for (const a of el.attributes || []) bits.push(a.value); for (const c of el.childNodes || []) { if (c.nodeType === 3) bits.push(c.nodeValue); else if (c.nodeType === 1) { bits.push(c.nodeName); walk(c); } } }; walk(doc.documentElement); flat = bits.join(' '); } } } catch { flat = raw; }
    const seen = new Set(), out = [];
    const add = v => { const k = lower(v); if (!seen.has(k) && out.length < 400) { seen.add(k); out.push(v); } };
    for (const m of flat.matchAll(/(?:^|[^0-9A-Za-z])0x([0-9a-fA-F]{8})(?![0-9A-Za-z])/g)) add('0x' + m[1].toUpperCase());
    for (const m of flat.matchAll(/(?:^|[^0-9A-Za-z_])([0-9a-fA-F]{8})(?![0-9A-Za-z_])/g)) if (/[a-f]/i.test(m[1])) add('0x' + m[1].toUpperCase());
    for (const m of flat.matchAll(/(?:^|[^0-9A-Za-z.])(-?\d{7,10})(?![0-9A-Za-z.])/g)) { const v = Number(m[1]); if (Math.abs(v) <= 4294967295 && Math.abs(v) > 65535) add('0x' + ((v >>> 0).toString(16).padStart(8, '0')).toUpperCase()); }
    for (const m of flat.matchAll(/\b([a-z][a-z0-9]*_(?:fr1|mr1|fb1|mb1|fo1|mo1)_\d{3}[a-z0-9_]*)\b/gi)) add(lower(m[1]));
    for (const m of flat.matchAll(/\b((?:cs|hc|[a-z]_[a-z]_[a-z])_[a-z0-9_]{3,60})\b/gi)) add(lower(m[1]));
    return out;
  }
  function impBody(A, h, n, kind) {
    const st = S.imp, R = reader(h), e = h.esc, xml = kind === 'xml', busy = R?.busy?.();
    const field = `<label class="nlt-lab" for="nl-w-tcode">${E(h, xml ? 'nltXmlLab' : 'nltCodeLab')}</label><textarea id="nl-w-tcode" class="nlt-in nlt-big" rows="${xml ? 6 : 4}" maxlength="400000" spellcheck="false" autocomplete="off" placeholder="${E(h, xml ? 'nltXmlPh' : 'nltCodePh')}">${e(st.text.slice(0, 400000))}</textarea>`;
    const file = `<div class="nlt-row">${fileField(h, 'nl-w-tfile', xml ? '.xml,.meta,.ymt,.txt' : '.json,.txt', T(h, xml ? 'nltXmlFile' : 'nltCodeFile'))}${st.file ? `<small class="nlt-sub">${e(st.file)}</small>` : ''}</div>`;
    const go = `<div class="nlt-acts">${btn(h, 'nlt-imp-go', 'nlwTImp', T(h, busy ? 'nlBusy' : 'nltReview'), {go:true, off:busy || !st.text.trim(), icon:'search'})}${st.text ? btn(h, 'nlt-imp-clear', 'nlwTImpClear', T(h, 'nltClear'), {}) : ''}</div>`;
    const found = st.xml ? `<p class="nlt-count">${E(h, st.xml.length ? 'nltXmlFound' : 'nltXmlNone', {n:num(h, st.xml.length)})}</p>` : '';
    return ui().note(h, T(h, xml ? 'nltXmlNote' : 'nltCodeNote')) + field + file + go + say(h, st.msg, 'info') + found + `<div class="nlt-imp">${R ? ours(R.results()) : ''}</div>`;
  }
  async function impRead(h, kind) {
    const R = reader(h), st = S.imp; if (!R || !st.text.trim()) return;
    st.msg = ''; let text = st.text;
    if (kind === 'xml') { st.xml = readXml(text); if (!st.xml.length) { R.reset(); redraw(h); return; } text = st.xml.join('\n'); }
    else {   // a looks file of ours: its codes; any other json: as it is (the reader takes what it knows of it)
      const mine = looksFile(text); if (mine) { text = mine.map(x=>x.code).filter(Boolean).join('\n') || text; st.msg = T(h, 'nltCodeOurs', {n:mine.length}); }
    }
    await R.read(text.slice(0, 64000), 'box');
    redraw(h);
  }
  const impPage = kind => ({
    title:(A, h)=>T(h, kind === 'xml' ? 'nltXmlTitle' : 'nltCodeTitle'), focus:'#nl-w-tcode', wide:false,
    opened:(h, arg)=>{ const R = reader(h); S.imp = {from:kind, text:'', file:'', msg:'', xml:null}; R?.reset?.(); if (arg?.text) { S.imp.text = cut(arg.text, 400000); S.imp.file = cut(arg.file, 80); void impRead(h, kind); } },
    body:(A, h, n)=>impBody(A, h, n, kind),
    after(root, h) { onFile(root, 'nl-w-tfile', (text, name, why)=>{ S.imp.file = cut(name, 80); if (text == null) { S.imp.msg = T(h, why === 'big' ? 'nltFileBig' : 'nltFileBad'); redraw(h); return; } S.imp.text = text.slice(0, 400000); redraw(h); void impRead(h, kind); }); },
    action(name, el, h) {
      if (name === 'nlwTap') { const R = reader(h); return !!R?.click(el.dataset.ap, el); }
      if (name === 'nlwTImp') { S.imp.text = h.find?.('#nl-w-tcode')?.value ?? S.imp.text; void impRead(h, kind); return true; }
      if (name === 'nlwTImpClear') { S.imp.text = ''; S.imp.file = ''; S.imp.msg = ''; S.imp.xml = null; reader(h)?.reset?.(); redraw(h); h.find?.('#nl-w-tcode')?.focus?.(); return true; }
      return false;
    },
    input(el, h) {
      if (el.id !== 'nl-w-tcode') return false;
      const old = S.imp.text; S.imp.text = String(el.value || '');
      const b = h.find?.('#nlt-imp-go'); if (b) b.disabled = !S.imp.text.trim();
      if (S.imp.text.length - old.length > 6 && S.imp.text.trim()) void impRead(h, kind);     // a paste is read at once, typing waits for the button
      return true;
    },
    key(ev, h) { if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey) && ev.target?.id === 'nl-w-tcode') { ev.preventDefault?.(); S.imp.text = ev.target.value; void impRead(h, kind); return true; } return false; },
  });

  // ================================================================== MY LOOKS ==================================================================
  const mineAll = A => (A?.mine?.() || []);
  const faceOf = L => typeof L.face === 'string' && L.face !== 'npc' ? L.face : '';
  const mineCode = (x, kind = 'all') => { const v = x.share, L = x.look || {}, name = cut(x.name, 30);
    if (kind === 'look') return xo(x.who, [], {name, look:v?.look || faceOf(L), parts:v?.parts || [], npc:v?.npc || null}) || xo(x.who, [], {name, look:v?.look || faceOf(L)});
    const kits = (v?.kits || L.wear || []).filter(k=>Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1])).slice(0, 24);
    if (kind === 'outfit') return xo(x.who, kits, {name});
    return v ? xo(x.who, kits, {name, look:v.look || '', parts:v.parts || [], npc:v.npc || null}) || xo(x.who, kits, {name, look:v.look || ''}) : xo(x.who, kits, {name, look:faceOf(L)}); };
  // our own file of kept looks: {astraxo:'looks', v:1, kind, made, looks:[{name, who:'female'|'male', code (XO), look}]}
  const OUTFIT_KEYS = ['wear', 'off', 'bare', 'dressed'], LOOK_KEYS = ['face', 'npc', 'hair', 'sets', 'ink', 'eyes', 'cos', 'ani', 'skin', 'take', 'parts'];
  function looksOut(A, kind) {
    const pick = l => { const o = {}; for (const k of kind === 'outfit' ? OUTFIT_KEYS : kind === 'look' ? LOOK_KEYS : [...OUTFIT_KEYS, ...LOOK_KEYS]) if (k in (l || {})) o[k] = l[k]; return o; };
    return JSON.stringify({astraxo:'looks', v:1, by:'Astra XO by JazzBuzz', kind, made:new Date().toISOString(), looks:mineAll(A).map(x=>({name:x.name, who:x.who ? 'male' : 'female', code:mineCode(x, kind), look:pick(x.look), ...(kind === 'all' && x.share ? {share:x.share} : {})}))}, null, 1);
  }
  function looksFile(text) {
    let d = null; try { d = JSON.parse(String(text || '').slice(0, 4e6)); } catch { return null; }
    if (!d || d.astraxo !== 'looks' || !Array.isArray(d.looks)) return null;
    return d.looks.filter(x=>x && typeof x === 'object' && ['female', 'male'].includes(x.who) && x.look && typeof x.look === 'object').slice(0, 200).map(x=>({name:cut(String(x.name || '').replace(/[\u0000-\u001f<>]/g, ' ').trim(), 40) || 'Look', who:x.who === 'male' ? 1 : 0,
      code:typeof x.code === 'string' && /^XO\d-[LJ]-[0-9A-Z-]{3,2100}$/.test(x.code) ? x.code : '', look:JSON.parse(JSON.stringify(x.look)), share:x.share && typeof x.share === 'object' ? JSON.parse(JSON.stringify(x.share)) : null}));
  }
  function looksIn(A, list) {
    const M = mineAll(A), base = Date.now(); let k = 0;
    for (const x of list) { const look = {face:'', dressed:false, npc:null, hair:{}, parts:{}, sets:{tattoos:[], skin:[], nails:[]}, ink:{add:[], off:[]}, wear:[], off:[], bare:false, eyes:'', cos:{on:[], off:[]}, ani:[], skin:null, take:null, ...x.look};
      M.unshift({who:x.who, at:base + k++, name:x.name, look, ...(x.share ? {share:x.share} : {})}); }
    const keep = M.slice(0, MINE_MOST); M.length = 0; M.push(...keep); store.set(MINE, keep);
    return Math.min(k, MINE_MOST);
  }
  function myBody(A, h, n) {
    const e = h.esc, U = ui(), st = S.my, off = h.blocked(), has = !!(A.rows?.(h, n) || []).length || !!A.S.look[n].off?.length;
    const F = A.favs?.() || new Set(), M = [...mineAll(A)].sort((a, b)=>(F.has('mine:' + b.at) - F.has('mine:' + a.at)) || b.at - a.at);
    const save = `<div class="nlt-row"><input type="text" id="nl-w-tmname" class="nlt-in" maxlength="40" autocomplete="off" value="${e(st.name)}" placeholder="${E(h, 'nltMyName')}" aria-label="${E(h, 'nltMyName')}">`
      + `<label class="nlt-tick" for="nl-w-tmboth"><input type="checkbox" id="nl-w-tmboth" data-action="nlwTMyBoth"${st.both ? ' checked' : ''}><span>${E(h, 'nltMyBoth')}</span></label>${btn(h, 'nlt-my-save', 'nlwTMySave', T(h, 'nltSave'), {go:true, off:!has && !st.both})}</div>`;
    const io = `<div class="nlt-row"><label class="nlt-lab" for="nl-w-tmkind">${E(h, 'nltMyKind')}</label><select id="nl-w-tmkind" class="nlt-in nlt-sel">${[['all', 'nltMyAll'], ['outfit', 'nltMyOutfit'], ['look', 'nltMyLook']].map(([k, w])=>`<option value="${k}"${st.kind === k ? ' selected' : ''}>${E(h, w)}</option>`).join('')}</select></div>`
      + `<div class="nlt-acts">${btn(h, 'nlt-my-export', 'nlwTMyExport', T(h, 'nltMyExport'), {icon:'download', off:!M.length})}${fileField(h, 'nl-w-tmfile', '.json,.txt', T(h, 'nltMyImport'))}</div>`;
    const card = x => { const fav = F.has('mine:' + x.at), ren = st.ren === x.at, code = mineCode(x);
      return `<article class="nlt-look" id="nlt-my-${x.at}" data-who="${x.who}"><span class="nlt-lpic">${A.minePicArt?.(x.at) || h.face?.(x.who) || ''}</span><div class="nlt-lbody">`
        + (ren ? `<input type="text" id="nl-w-tmren" class="nlt-in" maxlength="40" autocomplete="off" value="${e(st.renText)}" aria-label="${e(lw('mineNameLabel') || T(h, 'nltMyName'))}">` : `<b class="nlt-name">${e(x.name)}</b>`)
        + `<small class="nlt-sub"><span class="nlt-who ${x.who ? 'm' : 'f'}">${E(h, x.who ? 'nlMale' : 'nlFemale')}</span> ${e(A.summary ? A.summary(x.look) : '')}</small>`
        + `<div class="nlt-acts">${ren ? btn(h, 'nlt-my-renok', 'nlwTMyRenOk', T(h, 'nltOk'), {go:true, data:` data-at="${x.at}"`}) : btn(h, 'nlt-my-use-' + x.at, 'nlwTMyUse', T(h, 'nltUse'), {go:true, data:` data-at="${x.at}"`, off})
          + btn(h, 'nlt-my-ren-' + x.at, 'nlwTMyRen', T(h, 'nltRename'), {data:` data-at="${x.at}"`}) + (code ? btn(h, 'nlt-my-code-' + x.at, 'nlwTMyCode', T(h, 'nltCopyCode'), {data:` data-at="${x.at}"`, icon:'copy'}) : '')}`
        + `${btn(h, 'nlt-my-del-' + x.at, 'nlwTMyDel', T(h, 'nltDelete'), {data:` data-at="${x.at}"`, icon:'x'})}<button type="button" class="nlt-heart${fav ? ' on' : ''}" id="nlt-my-fav-${x.at}" data-action="nlwTMyFav" data-at="${x.at}" aria-pressed="${fav}" title="${E(h, 'nltFav')}" aria-label="${E(h, 'nltFav')}: ${e(x.name)}">${A.star?.(fav) || '★'}</button></div></div></article>`; };
    const gone = st.gone ? `<div class="nlt-say ok" role="status">${h.icon('info')}<span>${E(h, 'nltMyGone', {name:st.gone.name})}</span>${btn(h, 'nlt-my-undo', 'nlwTMyUndel', T(h, 'nltUndo'), {icon:'undo'})}</div>` : '';
    return save + io + sayMsg(h, st.msg) + gone + (M.length ? `<div class="nlt-looks">${M.map(card).join('')}</div>` : U.empty(h, T(h, 'nltMyNone')));
  }
  function mySave(A, h, n) {
    const name = cut((h.find?.('#nl-w-tmname')?.value ?? S.my.name).replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim(), 40), want = S.my.both ? [n, 1 - n] : [n];
    let k = 0;
    for (const w of want) {
      const has = !!(A.rows?.(h, w) || []).length || !!A.S.look[w].off?.length; if (!has) continue;
      const before = mineAll(A)[0]?.at;
      A.S.n = w; try { lbAction(h, 'lkbSave'); } finally { A.S.n = n; }   // (the Look builder keeps the character shown; Save is its own, for this one)
      const x = mineAll(A)[0]; if (x && x.at !== before) { k++; if (name) { x.name = want.length > 1 ? `${name} · ${T(h, w ? 'nlMale' : 'nlFemale')}` : name; store.set(MINE, mineAll(A)); } }
    }
    S.my.msg = k ? T(h, 'nltMySaved', {n:k}) : '!' + T(h, 'nltMyEmpty'); if (k) S.my.name = '';
    redraw(h);
  }
  const mylooks = {
    title:(A, h)=>T(h, 'nltMyTitle'), side:true, focus:'#nl-w-tmname',
    opened:()=>{ S.my.msg = ''; S.my.ren = null; S.my.gone = null; },
    body:(A, h, n)=>myBody(A, h, n),
    after(root, h) { onFile(root, 'nl-w-tmfile', (text, name, why)=>{ const A = API(); if (text == null) { S.my.msg = '!' + T(h, why === 'big' ? 'nltFileBig' : 'nltFileBad'); redraw(h); return; }
      const L = looksFile(text); if (L) { const k = looksIn(A, L); S.my.msg = T(h, 'nltMyIn', {n:k}); redraw(h); return; }
      NW().open(h, 'code', {text, file:name}); }); },   // (another tool's file: Import code reads it)
    action(name, el, h) {
      const A = API(), d = el?.dataset || {}, n = n0(); if (!A) return false;
      const x = mineAll(A).find(y=>String(y.at) === String(d.at));
      switch (name) {
        case 'nlwTMyBoth': S.my.both = !S.my.both; redraw(h); return true;
        case 'nlwTMySave': mySave(A, h, n); return true;
        case 'nlwTMyExport': { const ok = download(`astraxo-looks-${S.my.kind}-${today()}.json`, looksOut(A, S.my.kind)); S.my.msg = ok ? T(h, 'nltMyOut', {n:mineAll(A).length}) : '!' + T(h, 'nltFail'); redraw(h); return true; }
        case 'nlwTMyUse': if (!x || h.blocked()) return true; if (x.who !== n) lbAction(h, 'lkbWho', {who:x.who}); lbAction(h, 'lkbUse', {at:x.at}); A.S.pop = ''; S.my.msg = T(h, 'nltMyIsOn', {name:x.name}); redraw(h); return true;
        case 'nlwTMyRen': if (x) { S.my.ren = x.at; S.my.renText = x.name; redraw(h); setTimeout(()=>{ const i = h.find?.('#nl-w-tmren'); i?.focus?.(); i?.select?.(); }, 0); } return true;
        case 'nlwTMyRenOk': { const y = mineAll(A).find(z=>String(z.at) === String(S.my.ren)), v = cut(String(h.find?.('#nl-w-tmren')?.value ?? S.my.renText).replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim(), 40); if (y && v) { y.name = v; store.set(MINE, mineAll(A)); } S.my.ren = null; redraw(h); return true; }
        case 'nlwTMyCode': if (x) void copyCode(h, mineCode(x), x.name); return true;
        case 'nlwTMyDel': if (x) { S.my.gone = {x, i:mineAll(A).indexOf(x), name:x.name}; lbAction(h, 'lkbDel', {at:x.at}); S.my.msg = ''; redraw(h); } return true;
        case 'nlwTMyUndel': { const g = S.my.gone; if (g) { const M = mineAll(A); M.splice(Math.min(g.i, M.length), 0, g.x); store.set(MINE, M); S.my.gone = null; } redraw(h); return true; }
        case 'nlwTMyFav': if (x) lbAction(h, 'lkbFav', {key:'mine:' + x.at}); redraw(h); return true;
      }
      return false;
    },
    input(el, h) {
      if (el.id === 'nl-w-tmname') { S.my.name = cut(el.value, 40); return true; }
      if (el.id === 'nl-w-tmren') { S.my.renText = cut(el.value, 40); return true; }
      if (el.id === 'nl-w-tmkind') { S.my.kind = ['outfit', 'look'].includes(el.value) ? el.value : 'all'; return true; }
      return false;
    },
    key(ev, h) {
      if (ev.key === 'Enter' && ev.target?.id === 'nl-w-tmren') { ev.preventDefault?.(); mylooks.action('nlwTMyRenOk', {dataset:{}}, h); return true; }
      if (ev.key === 'Escape' && ev.target?.id === 'nl-w-tmren') { ev.preventDefault?.(); S.my.ren = null; redraw(h); return true; }
      if (ev.key === 'Enter' && ev.target?.id === 'nl-w-tmname') { ev.preventDefault?.(); mySave(API(), h, n0()); return true; }
      return false;
    },
  };

  // ================================================================== HELP ==================================================================
  const helpPage = {
    title:(A, h)=>T(h, 'nltHelpTitle'),
    body(A, h, n) {
      const e = h.esc, L = (A.ideas?.(h, n) || []).slice(0, 4), off = h.blocked();
      const looks = L.length ? `<div class="nlt-ex">${L.map((x, i)=>`<button type="button" class="nlt-excard" id="nlt-help-${i}" data-action="nlwTHelpLook" data-i="${i}"${off ? ' disabled' : ''}><span class="nlt-expic">${A.facePic ? A.facePic(h, n, x.l) : ''}</span><b>${e(x.name)}</b></button>`).join('')}</div>` : '';
      return looks + `<ol class="nlt-steps">${[1, 2, 3].map(k=>`<li><b>${E(h, 'nltHelpS' + k)}</b> ${E(h, 'nltHelpT' + k)}</li>`).join('')}</ol>` + ui().note(h, T(h, 'nltHelpNote'));
    },
    foot:(A, h)=>`<div class="nlt-foot">${btn(h, 'nlt-help-go', 'nlwClose', T(h, 'nltHelpGo'), {go:true})}<button type="button" class="nlw-btn" id="nlt-help-dc" data-action="openDiscord">${h.icon('discord')}<span>${E(h, 'nltDiscord')}</span></button></div>`,
    action(name, el, h) {
      const A = API(), n = n0(); if (name !== 'nlwTHelpLook' || !A) return false;
      const x = (A.ideas?.(h, n) || [])[Number(el.dataset.i)]; if (!x || h.blocked()) return true;
      NW().close(h); void take(h, n, 'person', {look:x.l.id, name:x.name}); return true;
    },
  };

  // ================================================================== REPORT A TEST ==================================================================
  const KINDS = ['error', 'game', 'look', 'worked', 'idea', 'other'];
  function details(A, h) {
    const n = n0(), look = A?.S?.look?.[n] || {}, ver = (typeof document !== 'undefined' && document.querySelector('.edition .mono')?.textContent) || '', nav = typeof navigator !== 'undefined' ? navigator : {};
    const ua = nav.userAgent || '', br = /Edg\//.test(ua) ? 'Edge' : /Chrome\//.test(ua) ? 'Chrome' : /Firefox\//.test(ua) ? 'Firefox' : /Safari\//.test(ua) ? 'Safari' : 'other';
    return [`Astra XO ${ver}`.trim(), 'Page: Character Studio / NPC Editor', `Language: ${h.lang?.() || 'en'}`, `Browser: ${br}, window ${typeof window !== 'undefined' ? window.innerWidth + 'x' + window.innerHeight : '?'}`,
      `Character: ${n ? 'Male (Jason)' : 'Female (Lucia)'}`, `Picked: ${A?.summary ? A.summary(look) : '?'}`, `18+: ${window.NpcData?.adult?.() ? 'on' : 'off'}`, `Look code: ${lookCode(n, look, 'report') || '-'}`].join('\n');
  }
  const reportText = (A, h) => { const st = S.rep; return [`[${T(h, 'nltRepK_' + st.kind)}]`, st.text.trim(), st.discord.trim() ? `Discord: ${st.discord.trim()}` : '', st.details ? '---\n' + details(A, h) : ''].filter(Boolean).join('\n\n'); };
  const report = {
    title:(A, h)=>T(h, 'nltRepTitle'), focus:'#nl-w-trtext',
    opened:()=>{ S.rep.msg = ''; S.rep.see = false; },
    body(A, h) {
      const e = h.esc, st = S.rep;
      return ui().note(h, T(h, 'nltRepNote')) + `<label class="nlt-lab" for="nl-w-trtext">${E(h, 'nltRepWhat')} <em>${E(h, 'nltNeeded')}</em></label><textarea id="nl-w-trtext" class="nlt-in nlt-big" rows="4" maxlength="3000" placeholder="${E(h, 'nltRepPh')}">${e(st.text)}</textarea>`
        + `<label class="nlt-lab" for="nl-w-trkind">${E(h, 'nltRepKind')}</label><select id="nl-w-trkind" class="nlt-in nlt-sel">${KINDS.map(k=>`<option value="${k}"${st.kind === k ? ' selected' : ''}>${E(h, 'nltRepK_' + k)}</option>`).join('')}</select>`
        + `<label class="nlt-lab" for="nl-w-trdc">${E(h, 'nltRepDc')} <em>${E(h, 'nltOptional')}</em></label><input type="text" id="nl-w-trdc" class="nlt-in" maxlength="40" autocomplete="off" value="${e(st.discord)}">`
        + `<div class="nlt-row"><label class="nlt-tick" for="nl-w-trdet"><input type="checkbox" id="nl-w-trdet" data-action="nlwTRepDet"${st.details ? ' checked' : ''}><span>${E(h, 'nltRepDet')}</span></label>${btn(h, 'nlt-rep-see', 'nlwTRepSee', T(h, st.see ? 'nltRepHide' : 'nltRepSee'), {pressed:st.see})}</div>`
        + (st.see ? `<pre class="nlt-pre" id="nlt-rep-pre">${e(reportText(A, h))}</pre>` : '') + ui().note(h, T(h, 'nltRepHonest')) + sayMsg(h, st.msg);
    },
    foot:(A, h)=>`<div class="nlt-foot">${btn(h, 'nlt-rep-copy', 'nlwTRepCopy', T(h, 'nltRepCopy'), {go:true, icon:'copy', off:!S.rep.text.trim()})}<button type="button" class="nlw-btn" id="nlt-rep-dc" data-action="openDiscord">${h.icon('discord')}<span>${E(h, 'nltDiscord')}</span></button></div>`,
    action(name, el, h) {
      const A = API();
      if (name === 'nlwTRepDet') { S.rep.details = !S.rep.details; redraw(h); return true; }
      if (name === 'nlwTRepSee') { S.rep.see = !S.rep.see; redraw(h); return true; }
      if (name === 'nlwTRepCopy') {
        S.rep.text = h.find?.('#nl-w-trtext')?.value ?? S.rep.text; if (!S.rep.text.trim()) return true;
        const text = reportText(A, h);
        Promise.resolve().then(()=>navigator.clipboard.writeText(text)).then(()=>{ S.rep.msg = T(h, 'nltRepCopied'); redraw(h); }, ()=>{ S.rep.see = true; S.rep.msg = '!' + T(h, 'nltRepCopyNo'); redraw(h); });
        return true; }
      return false;
    },
    input(el, h) {
      if (el.id === 'nl-w-trtext') { S.rep.text = cut(el.value, 3000); const b = h.find?.('#nlt-rep-copy'); if (b) b.disabled = !S.rep.text.trim(); if (S.rep.see) { const p = h.find?.('#nlt-rep-pre'); if (p) p.textContent = reportText(API(), h); } return true; }
      if (el.id === 'nl-w-trdc') { S.rep.discord = cut(el.value, 40); return true; }
      if (el.id === 'nl-w-trkind') { S.rep.kind = KINDS.includes(el.value) ? el.value : 'other'; if (S.rep.see) redraw(h); return true; }
      return false;
    },
  };

  // ================================================================== CHROME HEARTS ==================================================================
  // the cross-patch jeans: the game's own pieces (a man's cut: dark b498a44a, grey 8eac7a7d; the blue c3eec7e4 an NPC's); what goes on is the engine's
  // answer for the character shown (any_piece: the piece where the game shows it, else its closest)
  const JEANS = {dark:'b498a44a', grey:'8eac7a7d'}, HERS = {dark:'898d03b9', grey:'5a0172c8'};   // (hers: the shops' studded wide leg jeans and worn frayed jeans, the closest a woman can wear)
  async function jeans(h, n, which) {
    const id = (n === 0 ? HERS : JEANS)[which]; if (!id || h.blocked()) return;
    S.ch.msg = '…'; redraw(h);
    let r = null;
    try { const body = {text:hex(id), who:n, limit:1, save:h.selected?.() || ''}; r = h.MOCK ? window.SaveDemoAnyPiece?.(body) : await h.request('any_piece', body); } catch { r = null; }
    const it = Array.isArray(r?.items) ? r.items[0] : null, real = !!(it && ['shop', 'npc'].includes(it.way) && it.id && (it.who === null || it.who === undefined || it.who === n));
    const use = real ? {id:it.id, state:it.state || BASE, name:it.name} : it?.use?.id ? {id:it.use.id, state:it.use.state || BASE, name:it.use.name} : null;
    if (!use) { S.ch.msg = '!' + T(h, 'nltChNo'); redraw(h); return; }
    const got = await take(h, n, 'piece', use);
    S.ch.msg = got?.ok === false ? '!' + (got.why || T(h, 'nltFail')) : real && n !== 0 ? T(h, 'nltChOn', {name:use.name || hex(use.id)}) : T(h, 'nltNear', {name:use.name || hex(use.id)});
    redraw(h);
  }
  function chromeCards(h, n) {
    const P = window.NpcData?.parts?.(h); if (!P) return null;
    const crosses = c => { for (let o = 5; o < (c.raw?.length || 0); o += 6) if (c.raw[o] & 1536) return true; return false; };      // (the list's own mark: crosses on the legs, on the sleeve)
    return P.cards.filter(c=>crosses(c) || /chrome\s*hearts|cross[\s-]*patch|\bpantsjeans_mr1_006_/i.test(`${c.name} ${c.label} ${c.model}`)).map(c=>{ const v = c.version(c.start); return {i:c.i, name:c.name || c.label, model:c.model, body:c.body, best:c.best, n:c.n, id:v.id, state:v.state, fit:window.NpcData.fits(c, n, false)}; }).sort((a, b)=>b.fit - a.fit).slice(0, 40);
  }
  const chrome = {
    title:(A, h)=>T(h, 'nltChTitle'), side:true,
    opened:()=>{ S.ch.msg = ''; },
    body(A, h, n) {
      const e = h.esc, off = h.blocked(), L = S.ch.show ? chromeCards(h, n) : null;
      const list = !S.ch.show ? '' : L === null ? (window.NpcData && !window.NpcData.failed?.('parts') && (!h.MOCK || window.NpcDemo) ? ui().busy(h) : ui().empty(h, T(h, 'nltNothing'))) : L.length ? `<div class="nlt-list">${L.map(c=>`<button type="button" class="nlt-li nlt-chli" id="nlt-ch-${c.i}" data-action="nlwTChCard" data-i="${c.i}"${off || c.best === 'u' || !c.fit ? ' disabled' : ''}><span class="nlt-chpic">${window.NpcData.art(h, c.id, c.model, '', c.state) || h.icon('shirt')}</span><b>${e(c.name)}</b><small>${e(c.fit ? T(h, HOW_WORD[c.best] || 'nltHowU') + ' · ' + T(h, 'nltCmpIds', {n:c.n}) : T(h, 'nltColOther', {who:T(h, 'jJ'.includes(c.body) ? 'nlMale' : 'nlFemale')}))}</small></button>`).join('')}</div>` : ui().empty(h, T(h, 'nltNothing'));
      return `<p class="nlt-text">${E(h, 'nltChText1')}</p><p class="nlt-text">${E(h, n ? 'nltChText2m' : 'nltChText2f')}</p>`
        + `<div class="nlt-acts">${btn(h, 'nlt-ch-dark', 'nlwTChJeans', T(h, 'nltChDark'), {data:' data-id="dark"', off:off || S.ch.msg === '…', go:true})}${btn(h, 'nlt-ch-grey', 'nlwTChJeans', T(h, 'nltChGrey'), {data:' data-id="grey"', off:off || S.ch.msg === '…', go:true})}</div>`
        + (S.ch.msg === '…' ? ui().busy(h) : sayMsg(h, S.ch.msg))
        + btn(h, 'nlt-ch-show', 'nlwTChShow', T(h, S.ch.show ? 'nltChHide' : 'nltChShow'), {pressed:S.ch.show, icon:'search'}) + list;
    },
    action(name, el, h) {
      const n = n0(), d = el?.dataset || {};
      if (name === 'nlwTChJeans') { void jeans(h, n, d.id); return true; }
      if (name === 'nlwTChShow') { S.ch.show = !S.ch.show; redraw(h); return true; }
      if (name === 'nlwTChCard') {
        const c = window.NpcData?.parts?.(h)?.cards?.find(x=>x.i === Number(d.i)); if (!c || h.blocked()) return true;
        const k = Math.max(0, c.codes.findIndex(x=>x.deco) < 0 ? c.start || 0 : c.codes.findIndex(x=>x.deco));      // (the version with the crosses)
        Promise.resolve(window.NpcPlaces?.press ? window.NpcPlaces.press(h, n, c, k) : c.best === 'g' ? take(h, n, 'piece', {id:c.codes[k].id, state:c.codes[k].state, name:c.name}) : {ok:false, why:T(h, 'nltFail')})
          .then(r=>{ S.ch.msg = r?.ok === false ? '!' + (r.why || T(h, 'nltFail')) : T(h, 'nltChOn', {name:c.name}); redraw(h); });
        return true; }
      return false;
    },
  };

  const PAGES = {tattoos, colours, compare, checks, code:impPage('code'), xml:impPage('xml'), mylooks, help:helpPage, report, chrome};
  function addAll() { const W = NW(); if (!W?.add) return false; for (const [k, p] of Object.entries(PAGES)) W.add(k, p); return true; }
  if (!addAll() && typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', addAll, {once:true});
  window.NpcTools = Object.freeze({pages:PAGES, readXml, looksFile, _state:S});
})();
