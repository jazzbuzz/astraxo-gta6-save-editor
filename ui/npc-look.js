'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-24 Custom Build, the NPC Editor (Trial): the column "Your look" (right of the figure; a strip under it on narrow pages). Drawn from the ONE
// draft of ui/look-builder.js (LookBuilder.api): it keeps no picks and writes nothing itself; every change goes through the api's own steps (Undo too).
//   NpcLook.build(A, h, n) -> html of the column, or undefined: while the big lists (window.NpcData) are not here, today's column is drawn as it was
//   NpcLook.after(root, h), .key(event, h) (Ctrl+Z / Ctrl+Y), .action(name, el, h) (nll...), .input(el, h) (nl-l-...)
// Its parts: the title with Undo, Redo, Clear; how many pieces are on; Keep it on (h.keepNote, while nothing is picked); In-game checks; Stop using NPC; hair colour (Mine, four quick ones, More
// colours); Modded pieces (the room left for them, 2026-12-28); eye colour (Mine, the colours, a dashed ring when they were made for another face, Glow on the figure only, demon eyes); Skin; the tattoo
// preview while the tattoos are open; a card for every piece (its exact picture with its credit, place, name, code / state, where it is from, all
// its versions, Compare IDs, the style arrows, the colour dots, lock, remove, favourite, Try NPC, Copy code: only our own XO codes, notes); the pieces
// "Not checked yet" (look.raw: looked at, never written); what is worn besides; how it stands, the Review and Keep in My looks (the api's foot).
(() => {
  const HEX8 = /^[0-9a-f]{8}$/, BASE = '44e21c90', QUICK = 4, MOST = 24;
  const S = {allHair:false, demon:false, last:'hair', msg:null, made:null, room:false};
  const D = () => window.NpcData || null, P = () => window.NpcPlaces || null, W = () => window.NpcWindows || null, F = () => window.NpcEditor?.fig || null;
  const win = name => !!W()?._pages?.has?.(name);
  const api = () => window.LookBuilder?.api || null;
  const t = (h, k, o) => o ? h.tv(k, o) : h.t(k);
  const parts = h => { try { return D()?.parts?.(h) || null; } catch { return null; } };
  const cardOf = (h, id, state) => { const k = String(id || '').toLowerCase(); if (!HEX8.test(k)) return null; try { return parts(h)?.at?.(k, String(state || BASE).toLowerCase())?.card || null; } catch { return null; } };   // (a code can stand in two cards: its state says which)
  const placeName = (h, card, fall) => { try { return (card && P()?.placeName?.(h, card.key)) || fall || card?.label || ''; } catch { return fall || ''; } };
  const art = (h, id, model) => { try { return D()?.art?.(h, id, model || '', 'nll-photo') || ''; } catch { return ''; } };
  const stateOf = (A, h, n, id) => A.S.look[n].wear.find(k=>k[0] === id)?.[1] || A.worn(h, n).all.find(x=>x.id === id)?.state || BASE;
  const btn = (h, cls, act, label, more = '', tip = '') => `<button type="button" class="${cls}" data-action="${act}"${more}${tip ? ` title="${h.esc(tip)}"` : ''}>${label}</button>`;

  // ---- the parts above the pieces ----------------------------------------------------------------------------------------------
  function tools(A, h, n, off) {
    const e = h.esc, look = A.S.look[n], out = [];
    if (win('checks')) out.push(btn(h, 'lkb-btn small nll-tool', 'nllChecks', `${h.icon('check')}<span>${e(t(h, 'nllChecks'))}</span>`, ' id="nll-checks"', t(h, 'nllChecksTip')));
    if (look.face) out.push(btn(h, 'lkb-btn small nll-tool', 'nllStop', `${h.icon('x')}<span>${e(t(h, 'nllStop'))}</span>`, ` id="nll-stop"${off ? ' disabled' : ''}`, t(h, 'nllStopTip')));
    return out.length ? `<div class="nll-tools" id="nll-tools">${out.join('')}</div>` : '';
  }
  // 2026-12-28 MODDED PIECES (Trial; the owner: "special pieces ... it should fit, room for ... take out ... maybe this will help our tool"): how many pieces the game does not sell this
  // character can keep, what takes the room, and Take off. The engine counts by its own rule (stay_on.py room): of this very draft a moment after the last change (h.places: the quiet
  // check's answer), of the save as it is while nothing is picked (outfit_studio's wear.room). Nothing is counted here; what was just taken off leaves the list at once
  function roomBox(A, h, n, off) {
    const q = h.places?.(n) || null, R = q?.row || A.S.wear[n]?.d?.wear?.room; if (!R || !(R.max > 0) || !Array.isArray(R.list)) return '';
    const e = h.esc, may = new Map(A.worn(h, n).all.map(x=>[x.id, !x.keep])), wait = q?.now === false;
    // (while the engine still counts: clothes that are not on any more leave the list at once; a part of the face or skin has its role and stays)
    const list = R.list.filter(x=>!wait || may.has(x.kit) || x.what !== 'worn' || !!x.role), used = wait ? list.length : R.used; if (!used) return '';
    const over = Math.max(0, used - R.max), free = Math.max(0, R.max - used), loose = over || wait ? 0 : list.filter(x=>!x.stays).length;   // loose: a save as it is, made so by another tool or an older version: a bad place, though there is room
    const said = x => h.placeSaid?.(x) || t(h, 'pcLateClothes'), nameOf = x => { const a = A.about(h, n, x.kit), own = a.name !== x.kit.toUpperCase() ? A.full(a) : ''; return own && !A.ADULT.test(own) ? own : said(x); };
    // the pieces that can come off, one by one; the rest (its face, hair, skin ..., what only a saved outfit has) in one line each, in plain words
    const line = (name, small, goes, more = '') => `<li class="nll-rrow${goes ? ' goes' : ''}"><span class="nll-rtext"><b>${e(name)}</b>${small ? `<small>${e(small)}</small>` : ''}${goes ? `<small class="nll-rgoes">${e(t(h, 'nllRoomGoes'))}</small>` : ''}</span>${more}</li>`;
    const stays = x => !!x.stays || wait, mine = list.filter(x=>HEX8.test(x.kit || '') && may.get(x.kit)), rest = list.filter(x=>!mine.includes(x));
    const rows = () => mine.map(x=>line(nameOf(x), '', !stays(x), btn(h, 'lkb-btn small', 'lkbTakeOff', e(t(h, 'wnTake')), ` data-id="${e(x.kit)}" aria-label="${e(`${t(h, 'wnTake')}: ${nameOf(x)}`)}"${off ? ' disabled' : ''}`))).join('')
      + [['nllRoomLook', x=>x.what !== 'saved'], ['nllRoomSaved', x=>x.what === 'saved']].flatMap(([word, is])=>[true, false].map(ok=>[word, ok, rest.filter(x=>is(x) && stays(x) === ok)])).filter(x=>x[2].length)
        .map(([word, ok, xs])=>line(`${t(h, word)} (${xs.length})`, [...new Set(xs.map(said))].join(', '), !ok)).join('');
    const say = over ? t(h, 'nllRoomOver', {n:over}) : loose ? t(h, 'nllRoomLoose', {n:loose}) : free ? t(h, 'nllRoomLeft', {n:free}) : t(h, 'nllRoomFull');
    return `<section class="nll-room${over || loose ? ' many' : ''}${wait ? ' wait' : ''}" id="nll-room" aria-label="${e(t(h, 'nllRoom'))}"><div class="nll-rhead"><b>${e(t(h, 'nllRoom'))}</b><span class="nll-rnum" id="nll-rnum">${e(t(h, 'nllRoomOf', {n:used, max:R.max}))}</span>`
      + (loose ? '' : `<span class="nll-rbadge" id="nll-rbadge" role="status">${h.icon(wait ? 'refresh' : over ? 'alert' : 'check')}<span>${e(t(h, wait ? 'nllRoomWait' : over ? 'nllRoomMany' : 'nllRoomFits'))}</span></span>`) + '</div>'
      + `<div class="nll-rbar" aria-hidden="true"><i style="--w:${Math.min(100, Math.round(used / R.max * 100))}%"></i></div>`
      + `<div class="nll-rline"><small>${e(say)}</small>${btn(h, 'nll-more', 'nllRoom', e(t(h, S.room ? 'nllRoomHide' : 'nllRoomShow')), ` id="nll-roombtn" aria-expanded="${S.room}" aria-controls="nll-roomlist"`)}</div>`
      + (S.room ? `<ul class="nll-rlist" id="nll-roomlist">${rows()}</ul><small class="nll-quiet">${e(t(h, 'nllRoomNote'))}</small>` : '') + '</section>';
  }
  // 2026-12-24 the hair colour a person of the big list has in the game, as a dot of its own beside Mine
  const theirColour = (h, look) => { const k = (look.person?.cols || []).find(x=>x[2] === '83bc550a'), t = k && window.NpcData?.parts?.(h)?.hues?.[k[0]]; return !t ? '#5a4330' : t[1] ? `linear-gradient(135deg,${t[0]} 50%,${t[1]} 50%)` : t[0]; };
  // the barber's colours of the hair (and Jason's beard): Mine, four quick ones and the one picked, More colours (its window, else all of them here)
  function hairRows(A, h, n, off) {
    const look = A.S.look[n], b = h.barber?.(), e = h.esc, who = A.WHO_KEY[n];
    if (!b?.data) { h.loadBarber?.(); return ''; }
    if (A.wholeOf(h, n) || (b.data.characters || []).find(c=>c.key === who)?.problem) return '';
    const rows = [['hair', 'colour', 'hairColour'], ['beard', 'beardColour', 'beardColour']].filter(([slot])=>(slot !== 'beard' || n === 1) && look.hair[slot]?.src !== 'lp' && (look.hair[slot] || slot === 'hair'));
    return rows.map(([, tone, word])=>{
      const list = (b.data.offer?.[who]?.[tone] || []).filter(o=>o && HEX8.test(o.id) && !A.ADULT.test(o.name || '')); if (!list.length) return '';
      const cur = look.hair[tone] || '', P = tone === 'colour' && !cur ? A.hueOn?.(h, n) : null, theirs = tone === 'colour' && look.person?.cols ? A.hueOn?.(h, n) || {name:look.person.name, off:true} : null, sw = o => { const s = (b.data.swatches?.[o.id] || []).filter(c=>/^#[0-9a-f]{6}$/i.test(c || '')); return s.length > 1 ? `linear-gradient(135deg,${s[0]} 50%,${s[1]} 50%)` : s[0] || '#777'; };
      const all = S.allHair && !win('colours'), shown = all ? list : list.filter((o, i)=>i < QUICK || o.id === cur);
      const more = win('colours') ? btn(h, 'nll-more', 'nllColours', e(t(h, 'nllMoreColours', {n:list.length})), ` id="nll-more-${tone}" data-kind="${tone}"`)
        : btn(h, 'nll-more', 'nllAllHair', e(t(h, all ? 'nllFewer' : 'nllMoreColours', {n:list.length})), ` id="nll-more-${tone}" aria-expanded="${all}"`);
      return `<div class="nll-line nll-hair" id="nll-hc-${tone}" role="group" aria-label="${e(A.w(word))}"><span class="nll-lab">${e(A.w(word))}</span><div class="nll-dots">`
        + `<button type="button" class="lkb-mine nll-mine${cur || (P && !P.now) ? '' : ' on'}" data-action="lkbColour" data-kind="${tone}" data-id="" aria-pressed="${!cur && !(P && !P.now)}" title="${e(A.w('minecHelp'))}"${off ? ' disabled' : ''}>${e(A.w('minec'))}</button>`
        + (theirs ? `<button type="button" class="lkb-dot nll-dot nll-theirs${P && !P.now ? ' on' : ''}" data-action="lkbColour" data-kind="${tone}" data-id="" data-who="person" aria-pressed="${!!(P && !P.now)}" aria-label="${e(theirs.name)}" title="${e(theirs.name)}" style="--c:${theirColour(h, look)}"${off ? ' disabled' : ''}></button>` : '')
        + shown.map(o=>`<button type="button" class="lkb-dot nll-dot${cur === o.id ? ' on' : ''}" data-action="lkbColour" data-kind="${tone}" data-id="${e(o.id)}" aria-pressed="${cur === o.id}" aria-label="${e(o.name)}" title="${e(o.name)}" style="--c:${sw(o)}"${off ? ' disabled' : ''}></button>`).join('')
        + `${more}</div></div>`;
    }).join('');
  }
  // the eyes of other people: Mine, their colours (a dashed ring: made for another face), Glow (only the figure), the demons' eyes
  function eyeRow(A, h, n, off) {
    const look = A.S.look[n], e = h.esc; if (A.wholeOf(h, n)) return '';
    let list = []; try { list = A.eyeOffer(h, n) || []; } catch { list = []; }
    if (!list.length) return '';
    const face = look.face && look.face !== 'npc' ? look.face : '', cur = look.eyes && look.eyes !== 'own' ? look.eyes : '';
    const far = x => !(x.e?.looks || []).includes(face || '-'), demon = x => /demon/i.test([x.name, ...(x.e?.names || []), ...(x.e?.looks || [])].join(' ')) || !x.colour;
    const plain = list.filter(x=>!demon(x)), dem = list.filter(demon), open = S.demon || dem.some(x=>x.id === cur);
    const dot = x => { const on = cur === x.id, f = far(x), say = x.name + (f ? ' · ' + t(h, 'nllFar') : '');
      return `<button type="button" class="lkb-dot nll-dot nll-eye${on ? ' on' : ''}${f ? ' far' : ''}" data-action="lkbEyes" data-id="${e(x.id)}" aria-pressed="${on}" aria-label="${e(say)}" title="${e(say)}" style="--c:${x.colour || '#4a2340'}"${off ? ' disabled' : ''}></button>`; };
    const g = F(), glowOn = !!g?.state?.()?.eyeGlow;
    const glow = typeof g?.eyeGlow === 'function' ? btn(h, `nll-chip${glowOn ? ' on' : ''}`, 'nllGlow', e(t(h, 'nllGlow')), ` id="nll-glow" aria-pressed="${glowOn}"`, t(h, 'nllGlowTip')) : '';
    const demBtn = dem.length ? btn(h, `nll-chip${open ? ' on' : ''}`, 'nllDemon', e(t(h, 'nllDemon', {n:dem.length})), ` id="nll-demon" aria-expanded="${open}"`) : '';
    const picked = list.find(x=>x.id === cur), note = picked && far(picked) ? `<p class="nll-note" id="nll-eyenote">${e(t(h, 'nllEyeNote'))}</p>` : '';
    return `<div class="nll-line nll-eyes" id="nll-eyes" role="group" aria-label="${e(t(h, 'nllEyes'))}"><span class="nll-lab">${e(t(h, 'nllEyes'))}</span><div class="nll-dots">`
      + `<button type="button" class="lkb-mine nll-mine${cur ? '' : ' on'}" id="nll-eyemine" data-action="lkbEyes" data-id="own" aria-pressed="${!cur}"${off ? ' disabled' : ''}>${e(A.w('minec'))}</button>${plain.map(dot).join('')}</div>`
      + (glow || demBtn ? `<div class="nll-chips">${glow}${demBtn}</div>` : '')
      + (open ? `<div class="nll-chips nll-demons">${dem.map(x=>`<button type="button" class="nll-chip nll-dem${cur === x.id ? ' on' : ''}" data-action="lkbEyes" data-id="${e(x.id)}" aria-pressed="${cur === x.id}"${off ? ' disabled' : ''}>${e(x.name)}</button>`).join('')}</div>` : '') + `${note}</div>`;
  }
  function skinLine(A, h, n) {
    let b = ''; try { b = A.skinBtn(h, n) || ''; } catch { b = ''; }
    return `<div class="nll-line nll-skin" id="nll-skin"><span class="nll-lab">${h.esc(t(h, 'nllSkin'))}</span>${b || `<small class="nll-quiet">${h.esc(A.skinOf?.(h, n)?.same ? window.NpcParts.say(h, 'csSkinSame') : t(h, 'nllNoSkin'))}</small>`}</div>`;
  }
  // while the tattoos are open the clothes come off the figure: one card says so, with the tattoo window and Done (back to where the user was)
  function tatCard(A, h) {
    if (!String(A.S.slot || '').startsWith('tt:')) return '';
    const e = h.esc;
    return `<div class="nll-tat" id="nll-tat" role="note"><b>${e(t(h, 'nllTatTitle'))}</b><small>${e(t(h, 'nllTatNote'))}</small><div class="nll-chips">`
      + (win('tattoos') ? btn(h, 'lkb-btn small', 'nllTats', e(t(h, 'nllTats')), ' id="nll-tats"') : '') + btn(h, 'lkb-btn small', 'nllTatDone', e(t(h, 'nllDone')), ' id="nll-tatdone"') + `</div></div>`;
  }

  // ---- the cards of the pieces --------------------------------------------------------------------------------------------------
  // where a piece comes from, in words
  function fromWord(A, h, n, r) {
    const look = A.S.look[n];
    if (r.raw) return t(h, 'nlUnproven');
    if (r.lock === 'face') return look.face === 'npc' ? t(h, 'nllFromNpc') : r.tag || '';
    if (r.id && look.wear.some(k=>k[0] === r.id)) return look.src?.[r.id] || (r.tag && r.tag !== A.w('tagSave') ? r.tag : t(h, 'nllFromCat'));   // (whose clothes: the person's or the outfit's name)
    return r.tag || '';
  }
  // 2026-12-24 every version of a card as his list writes it: "n · colour · its name in the game · code / state" (the colour: the family of its cloth's tone).
  // One shoe (or glove) of a pair stands there only when the card has no pair of that code. The lines of a card are kept (a shoe has up to 340 of them)
  const hex6 = x => /^#?[0-9a-f]{6}$/i.test(String(x || '')), keyOf = c => c.id + (c.state || BASE), COLOURS = new Map(), LINES = new WeakMap();
  function colourWord(h, c) {
    const tone = String(c.tone || ''), key = [h.lang?.() || 'en', tone, c.rgb || ''].join('|'); if (COLOURS.has(key)) return COLOURS.get(key);
    const fam = (()=>{ try { return window.OutfitCatalog?.family?.(hex6(tone) ? {tone:'', rgb:'#' + tone.replace('#', '')} : {tone, rgb:c.rgb || ''}) || ''; } catch { return ''; } })();
    const said = fam ? h.t('ostFam_' + fam) : '', word = said && said !== 'ostFam_' + fam ? said : hex6(tone) ? '' : tone;
    COLOURS.set(key, word); return word;
  }
  // 2026-12-25 (seen on the owner's page: "55 \u00b7 Blue" for black studded shoes): the colour as the piece's own name says it, "(Black Leather Studded)"; the family of
  // the tone only where the name says none -> [the colour's words, the name without them]
  const ownWord = (h, c, name) => { const m = /^(.*\S)\s*\(([^()]{2,60})\)$/.exec(name || ''); return m ? [m[2], m[1]] : [colourWord(h, c), name || '']; };
  function linesOf(A, h, card) {
    const more = !!D()?.adult?.(), key = (h.lang?.() || 'en') + more, had = LINES.get(card); if (had?.key === key) return had.rows;
    const pair = new Set(card.codes.filter(c=>!c.side).map(c=>c.id));
    const rows = card.codes.map((c, k)=>({k, id:c.id, state:c.state || BASE, one:!!c.side && pair.has(c.id),
      html:h.esc([k + 1, ...ownWord(h, c, c.name && (more || !A.ADULT.test(c.name)) ? c.name : ''), c.side ? t(h, 'nllOneSide') : '', `${c.id} / ${c.state || BASE}`].filter(Boolean).join(' · '))}));
    LINES.set(card, {key, rows}); return rows;
  }
  // which version of the card is worn: the same code and state, else the same code
  const atOf = (list, id, state) => { const i = list.findIndex(c=>c.id === id && (!state || (c.state || BASE) === state)); return i >= 0 ? i : list.findIndex(c=>c.id === id); };
  // what the arrows go through (NpcData.walk): not the forms the game never uses for the piece, not one shoe of a pair; the list has them all
  // (2026-12-24 NO DEAD ENDS: n given, only the versions that go on in this save for character n, and the worn one)
  const openK = (card, k, n) => typeof D()?.open !== 'function' || !(n === 0 || n === 1) || D().open(card, k, n);
  const walkOf = (card, at, n) => { const W = D()?.walk; return (W ? W(card, card.codes[at] ? keyOf(card.codes[at]) : '', n) : card.codes).map(c=>({c, k:Number.isInteger(c.k) ? c.k : card.codes.indexOf(c)})); };
  function versions(A, h, n, r, card, i, off, state = '') {
    const list = card ? linesOf(A, h, card).filter(c=>c.id === r.id && (!state || c.state === state) || openK(card, c.k, n)) : (r.sw || []).map((v, k)=>({k, id:v.id, state:v.state || BASE, html:h.esc([k + 1, colourWord(h, v), `${v.id} / ${v.state || BASE}`].filter(Boolean).join(' · '))}));
    if (list.length < 2) return '';
    const at = atOf(list, r.id, state), words = h.esc(t(h, 'nllVersions', {n:list.length}));
    return `<label class="nll-ver"><span class="nll-sr">${words}</span><select id="nl-l-ver-${i}" data-id="${h.esc(r.id)}" data-state="${h.esc(state)}" data-card="${card ? 1 : 0}" title="${words}"${off ? ' disabled' : ''}>`
      + (at < 0 ? `<option value="" selected>${words}</option>` : '') + list.map((c, j)=>c.one && j !== at ? '' : `<option value="${c.k}"${j === at ? ' selected' : ''}>${c.html}</option>`).join('') + `</select></label>`;
  }
  // "‹ style n of N ›" and the colour dots through the card's versions (one press: that version on in place of the worn one, NpcPlaces.press)
  function cardSteps(A, h, n, r, card, off, state = '') {
    if (!card || card.codes.length < 2 || typeof P()?.press !== 'function') return null;
    const e = h.esc, at = atOf(card.codes, r.id, state); if (at < 0) return null;
    const me = card.codes[at], walk = walkOf(card, at, n), dis = walk.length < 2 || off ? ' disabled' : '', its = ` data-id="${e(r.id)}" data-state="${e(state)}"`;
    const step = `<div class="lkb-step nll-step"${walk.length < card.codes.length ? ` title="${e(t(h, 'nllSkip', {k:walk.length, n:card.codes.length}))}"` : ''}><button type="button" class="lkb-arrow" data-action="nllStep"${its} data-dir="-1" aria-label="${e(A.w('prev'))}"${dis}>‹</button>`
      + `<span>${e(A.w('style', {k:at + 1, n:card.codes.length}))}</span><button type="button" class="lkb-arrow" data-action="nllStep"${its} data-dir="1" aria-label="${e(A.w('next'))}"${dis}>›</button></div>`;
    const all = (D()?.dots?.(card, n) || []).filter(c=>c === me || openK(card, c.k, n)), col = c => c.cs || c.col || c.tone || '', mine = all.find(c=>c === me) || all.find(c=>col(c) === col(me)), dots = all.slice(0, MOST); if (mine && !dots.includes(mine)) dots[dots.length - 1] = mine;
    const sw = dots.length > 1 ? `<div class="lkb-swatches nll-sw" role="group" aria-label="${e(r.name)}">${dots.map(c=>{ const k = Number.isInteger(c.k) ? c.k : card.codes.indexOf(c), say = [colourWord(h, c) || A.w('colour', {k:k + 1, n:card.codes.length}), `${c.id} / ${c.state || BASE}`].join(' · ');
      return `<button type="button" class="lkb-sw${c === mine ? ' on' : ''}" data-action="nllPress"${its} data-k="${k}" aria-pressed="${c === mine}" title="${e(say)}" aria-label="${e(say)}" style="--sw:#${e(String(c.tone || '777777').replace('#', ''))}"${off ? ' disabled' : ''}></button>`; }).join('')}</div>` : '';
    return {step, sw, note:me.u === 5 ? t(h, 'nllBlank') : me.u > 2 ? t(h, 'nllRare') : ''};
  }
  // HOOK for ui/look-builder.js wearing(): the version list of a piece worn now (its row in "… wears now"), '' when its card has one version or none
  function verMenu(h, n, id, state, i) {
    const A = api(), c = cardOf(h, id, state); if (!A || !c) return '';
    try { return versions(A, h, n, {id:String(id).toLowerCase(), sw:null}, c, 'w' + i, h.blocked(), String(state || '')); } catch { return ''; }
  }
  function card(A, h, n, r, i, off) {
    const e = h.esc, who = A.WHO_KEY[n], locked = !r.raw && A.S.locks[n].has(r.lock);
    const id = r.id || '', state = r.raw ? r.state : id ? stateOf(A, h, n, id) : '', c = id ? cardOf(h, id, state) : null;
    const cf = c || (/^(?:bb|cos):/.test(r.fav || '') ? cardOf(h, r.fav.split(':').pop(), '') : null), what = cf && window.NpcPlaces?.favOf ? window.NpcPlaces.favOf(cf) : r.fav, fk = who + ':' + what, fav = !!what && A.favs().has(fk);   // (2026-12-24: the star of its card in the list)
    let pic = id ? (!r.raw && A.wornArt?.(h, n, id, state, 'nll-photo')) || art(h, id, c?.model || r.model) : '';
    if (!pic) { try { pic = r.raw ? A.exact(h, n, id, '', 'hanger') : id ? A.exact(h, n, r.t3, r.pic, 'hanger', r.tone) : r.pic || A.exact(h, n, r.t3, '', 'hanger'); } catch { pic = r.pic || ''; } }
    const place = r.raw ? placeName(h, c, r.place) : c ? placeName(h, c, r.slot) : r.slot;
    const code = id && HEX8.test(id) ? `<code class="nll-code" title="${e(t(h, 'nllCodeTip'))}">${e(id)} / ${e(state || BASE)}</code>` : '';
    const from = fromWord(A, h, n, r);
    // (2026-12-25 a card of one version has no arrows: the shop's lead into another card, whose arrows do not come back to this one)
    const stepper = r.step && !(c && c.codes.length < 2) ? `<div class="lkb-step nll-step"><button type="button" class="lkb-arrow" data-action="${r.step.act}" data-dir="-1" ${r.step.data} aria-label="${e(A.w('prev'))}"${off ? ' disabled' : ''}>‹</button><span>${e(A.w('style', {k:r.step.k + 1, n:r.step.total}))}</span><button type="button" class="lkb-arrow" data-action="${r.step.act}" data-dir="1" ${r.step.data} aria-label="${e(A.w('next'))}"${off ? ' disabled' : ''}>›</button></div>` : '';
    const sw = r.sw ? `<div class="lkb-swatches nll-sw" role="group" aria-label="${e(r.name)}">${r.sw.slice(0, MOST).map((v, k)=>{ const say = v.tone || A.w('colour', {k:k + 1, n:r.sw.length});
      return `<button type="button" class="lkb-sw${v.id === id ? ' on' : ''}" data-action="lkbTone" data-id="${e(id)}" data-to="${e(v.id)}" aria-pressed="${v.id === id}" title="${e(say)}" aria-label="${e(say)}" style="--sw:${A.swatch(v)}"${off ? ' disabled' : ''}></button>`; }).join('')}</div>` : '';
    const ver = id ? versions(A, h, n, r, c, i, off, state) : '', cs = id && !r.raw ? cardSteps(A, h, n, r, c, off, state) : null;
    const notes = [r.same3d ? A.w('sameColours') : '', cs ? cs.note : r.step && c && c.codes.length > r.step.total ? t(h, 'nllSkip', {k:r.step.total, n:c.codes.length}) : '', r.raw ? t(h, 'nlUnprovenTip') : '',
      r.raw && id && window.Stage3D?.hasModel?.(who, id) === false ? t(h, 'nllNoFig') : ''].filter(Boolean);
    const dress = r.dress ? dressBox(A, h, n, r, off) : '';
    const copy = r.raw ? (HEX8.test(id) && window.XOCodes ? 'nllCopyRaw' : '') : r.copy ? 'nllCopy' : '';
    const copyBtn = copy ? `<button type="button" class="nll-chip lkb-copy nll-copy" data-action="${copy}" data-id="${e(r.raw ? id : r.copy)}" data-state="${e(state || BASE)}" data-name="${e(r.name)}" aria-label="${e(h.t('wnCopy') + ': ' + r.name)}">${h.icon('copy')}<span>${e(h.t('wnCopy'))}</span></button>` : '';
    const acts2 = [ver, copyBtn, id && win('compare') ? btn(h, 'nll-chip', 'nllCompare', e(t(h, 'nllCompare')), ` data-id="${e(id)}" data-state="${e(state || BASE)}"`) : ''].filter(Boolean).join('');
    return `<li class="lkb-row nll-card${r.raw ? ' raw' : ''}" id="nll-card-${i}"><span class="lkb-rart nll-art">${pic || `<span class="lkb-ph" aria-hidden="true">${h.icon('shirt')}</span>`}</span>`
      + `<div class="lkb-rtext nll-text"><div class="lkb-rslot">${e(place)}</div><div class="lkb-rname" title="${e(r.name)}">${e(r.name)}</div>`
      + (code || from ? `<div class="nll-meta">${code}${from ? `<span class="nll-from${r.raw ? ' raw' : ''}"${r.raw ? ` title="${e(t(h, 'nlUnprovenTip'))}"` : ''}>${e(from)}</span>` : ''}</div>` : '')
      + (acts2 ? `<div class="nll-acts2">${acts2}</div>` : '') + (r.raw && S.made?.id === id ? `<code class="nll-made">${e(S.made.code)}</code>` : '') + (cs ? cs.step + (cs.sw || sw) : stepper + sw) + (notes.length ? `<small class="nll-notes">${notes.map(e).join(' ')}</small>` : '') + dress + `</div>`
      + `<div class="lkb-acts nll-acts">`
      + (r.raw ? '' : `<button type="button" class="lkb-act lkb-lock${locked ? ' on' : ''}" data-action="lkbLock" data-key="${e(r.lock)}" aria-pressed="${locked}" title="${e(A.w(locked ? 'unlock' : 'lock'))}" aria-label="${e(A.nw(h, locked ? 'aLocked' : 'aLock') + ': ' + r.name)}">${h.icon('lock')}<span>${e(A.nw(h, locked ? 'aLocked' : 'aLock'))}</span></button>`)
      + `<button type="button" class="lkb-act lkb-x" data-action="${r.raw ? 'nllRawOff' : r.act}" ${r.raw ? `data-id="${e(id)}"` : r.data} title="${e(A.w('take'))}" aria-label="${e(A.nw(h, 'aRemove') + ': ' + r.name)}"${off ? ' disabled' : ''}>${h.icon('x')}<span>${e(A.nw(h, 'aRemove'))}</span></button>`
      + (what ? `<button type="button" class="lkb-act lkb-heart small${fav ? ' on' : ''}" data-action="lkbFav" data-key="${e(fk)}" aria-pressed="${fav}" title="${e(A.w(fav ? 'favDel' : 'favAdd'))}" aria-label="${e(A.nw(h, 'aFav') + ': ' + r.name)}">${A.star(fav)}<span>${e(A.nw(h, 'aFav'))}</span></button>` : '') + `</div></li>`;
  }
  // a person's clothes along or not (the api's own box when it has one: with how many of them can show)
  function dressBox(A, h, n, r, off) {
    const own = typeof A.dressBox === 'function' ? A.dressBox(h, n, r) : null; if (typeof own === 'string') return own;
    const e = h.esc, on = !!A.S.look[n].dressed;
    return `<label class="lkb-dress"><input type="checkbox" id="lkb-dress" data-action="lkbDress"${on ? ' checked' : ''}${off ? ' disabled' : ''}><span>${e(A.nw(h, r.body === 'own' ? 'dressWithBody' : 'dressWith', {name:r.name}))}</span></label>`;
  }
  // which rows have a code of ours: a piece of clothing worn (not 18+), or a part the share code holds (hair, eyes, a shop's item, a tattoo ...)
  function copyKey(A, h, n, r) {
    if (!window.XOCodes) return '';
    if (r.id && HEX8.test(r.id)) return A.worn(h, n).all.some(y=>y.id === r.id) && !A.ADULT.test(r.name || '') ? r.id : '';
    if (typeof A.partShare === 'function') { try { return r.lock && A.partShare(h, n, r.lock) ? r.lock : ''; } catch { return ''; } }
    return /^(hair|beard|brows|lashes|eyes|cos:|tt:|set:)/.test(r.lock || '') ? r.lock : '';
  }
  function rawRows(A, h, n) {
    // (the Look builder's own list of them: with the 18+ switch off its pieces are not in the list, so not here either)
    return A.rawList(h, n).map(x=>{ const k = String(x.id).toLowerCase(); return {raw:true, id:k, state:x.state, name:x.name, place:x.key, model:x.model, fav:'raw:' + k, lock:'raw:' + k}; });
  }

  function build(A, h, n) {
    if (!parts(h)) return undefined;                       // (the lists are not here: today's column, as it was)
    try { P()?.gate?.(A, h, n); } catch { /* (what this save opens: the version lists below follow it) */ }
    const e = h.esc, look = A.S.look[n], off = h.blocked();
    const R = A.rows(h, n).map(r=>({...r, copy:copyKey(A, h, n, r)})), X = rawRows(A, h, n), Wn = A.worn(h, n);
    const on = R.length + X.length + Wn.stay.length + (A.headOn?.(h, n) || []).filter(x=>!x.why).length, any = R.length || X.length || look.off?.length;
    const count = on ? (on === 1 ? A.w('countOne') : A.w('count', {n:on})) : A.w('empty');
    const ink = typeof A.inkLine === 'function' ? A.inkLine(h, n) || '' : '';
    const one = typeof A.oneToneNote === 'function' ? A.oneToneNote(h, n) || '' : '';
    const said = S.msg && S.msg.n === n && S.msg.at === A.S.hist[n].length ? `<p class="lkb-msg ok nll-say" id="nll-say" role="status">${e(S.msg.text)}</p>` : '';
    return `<div class="lkb-buildhead nll-head"><h3>${e(A.w('yours'))}</h3><div class="lkb-headacts"><button type="button" class="lkb-btn small" id="lkb-undo" data-action="lkbUndo" title="${e(t(h, 'nllKeyUndo'))}"${off || !A.S.hist[n].length ? ' disabled' : ''}>${e(A.w('undo'))}</button>`
      + `<button type="button" class="lkb-btn small" id="lkb-redo" data-action="lkbRedo" title="${e(t(h, 'nllKeyRedo'))}"${off || !A.S.redo[n].length ? ' disabled' : ''}>${e(A.w('redo'))}</button><button type="button" class="lkb-btn small" id="lkb-clear" data-action="nllClear"${off || !any ? ' disabled' : ''}>${e(A.w('clear'))}</button></div></div>`
      + `<p class="lkb-count nll-count" id="nll-count">${e(count)}</p>${any ? '' : h.keepNote?.(n) || ''}${said}${tools(A, h, n, off)}${roomBox(A, h, n, off)}<div class="nll-looks" id="nll-looks">${hairRows(A, h, n, off)}${eyeRow(A, h, n, off)}${skinLine(A, h, n)}</div>${ink}${tatCard(A, h)}`
      + `<ul class="lkb-picks nll-picks" id="lkb-picks">${[...R, ...X].map((r, i)=>card(A, h, n, r, i, off)).join('')}</ul>${A.wearing(h, n)}${one}`
      + `<div class="lkb-foot" id="lkb-foot">${A.foot(h, n, any, off)}</div>`;
  }

  // ---- what the buttons do --------------------------------------------------------------------------------------------------------
  const redraw = h => { const A = api(); if (A?.redraw) A.redraw(); else if (!h.paint?.()) h.render?.(); };
  async function copyRaw(h, n, el) {
    const id = String(el.dataset.id || '').toLowerCase(), state = String(el.dataset.state || BASE).toLowerCase();
    const code = HEX8.test(id) ? window.XOCodes?.make?.(n, [[id, HEX8.test(state) ? state : BASE]], {name:String(el.dataset.name || '').slice(0, 32)}) || '' : '';
    if (!code) { h.toast?.(t(h, 'nllNoCode')); return; }
    S.made = {id, code}; redraw(h);                  // (the code stands in the card too: a browser that does not let us copy leaves it to mark)
    try { await h.copy(code); h.toast?.(h.tv('wnCopied', {name:el.dataset.name || id})); } catch { h.toast?.(h.t('wnCopyNo'), 'error'); }
  }
  function action(name, el, h) {
    const A = api(); if (!A || !/^nll[A-Z]/.test(name || '')) return false;
    const n = A.S.n, d = el?.dataset || {}, look = A.S.look[n];
    switch (name) {
      case 'nllChecks': W()?.open?.(h, 'checks'); return true;
      case 'nllColours': W()?.open?.(h, 'colours', d.kind || 'colour'); return true;
      case 'nllAllHair': S.allHair = !S.allHair; redraw(h); return true;
      case 'nllRoom': S.room = !S.room; redraw(h); return true;   // 2026-12-28 the list of the box "Modded pieces"
      case 'nllDemon': S.demon = !S.demon; redraw(h); return true;
      case 'nllGlow': { const g = F(); if (typeof g?.eyeGlow === 'function') g.eyeGlow(!g.state?.()?.eyeGlow); redraw(h); return true; }
      case 'nllTats': W()?.open?.(h, 'tattoos'); return true;
      case 'nllTatDone': A.action('lkbSlot', {dataset:{slot:S.last && !S.last.startsWith('tt:') ? S.last : 'hair'}}, h); return true;
      case 'nllCompare': W()?.open?.(h, 'compare', {id:String(d.id || ''), state:String(d.state || BASE), card:cardOf(h, d.id, d.state)}); return true;
      case 'nllCopy': { const before = A.S.made; void A.copyOne(h, n, String(d.id || '')); if (A.S.made === before) h.toast?.(t(h, 'nllNoCode')); return true; }
      case 'nllCopyRaw': void copyRaw(h, n, el); return true;
      case 'nllStep': case 'nllPress': {   // 2026-12-24 the card's arrows and colour dots: that version on in place of the worn one
        const c = cardOf(h, d.id, d.state); if (!c || h.blocked?.() || typeof P()?.press !== 'function') return true;
        const at = atOf(c.codes, String(d.id || '').toLowerCase(), String(d.state || '')), walk = walkOf(c, at, n), j = walk.findIndex(x=>x.k === at);
        const k = name === 'nllPress' ? Number(d.k) : walk.length > 1 && j >= 0 ? walk[(j + Number(d.dir || 1) + walk.length) % walk.length].k : -1;
        if (!Number.isInteger(k) || k < 0 || k === at || !c.codes[k] || !openK(c, k, n)) return true;
        void Promise.resolve(P().press(h, n, c, k)).catch(()=>{}).finally(()=>redraw(h)); return true; }
      case 'nllRawOff': { const id = String(d.id || '').toLowerCase(); A.step(l=>{ l.raw = (l.raw || []).filter(x=>String(x?.[0] || '').toLowerCase() !== id); }); redraw(h); return true; }
      case 'nllClear': {   // Clear (locked pieces stay), and the pieces not checked yet with it, in the same step
        const had = (look.raw || []).length, steps = A.S.hist[n].length; A.action('lkbClear', el, h);
        const L = A.S.look[n]; if (!had || !(L.raw || []).length) return true;
        if (A.S.hist[n].length > steps) { L.raw = []; A.mark?.(n); } else A.step(l=>{ l.raw = []; });   // (one step: Undo brings both back)
        redraw(h);
        return true;
      }
      case 'nllStop': {    // the NPC goes, what it wore stays on as the user's own pieces
        if (!look.face) return true;
        const keep = A.worn(h, n).all.filter(x=>x.src === 'look' && HEX8.test(x.id || '')).map(x=>[x.id, x.state || BASE]);
        const was = look.face === 'npc' ? look.npc?.name || 'NPC' : A.lookOf(h, n, look.face)?.name || look.face;
        const did = A.step(l=>{ l.face = ''; l.skin = null; l.dressed = false; l.npc = null; l.take = null;
          for (const k of keep) if (!l.wear.some(y=>y[0] === k[0]) && l.wear.length < MOST) l.wear.push(k); });
        if (did) S.msg = {n, at:A.S.hist[n].length, text:t(h, keep.length ? 'nllStopped' : 'nllStopped0', {name:was, n:keep.length})};
        redraw(h); return true;
      }
    }
    return false;
  }
  function input(el, h) {
    const A = api(); if (!A || !/^nl-l-ver-/.test(el?.id || '')) return false;
    if (h.blocked?.()) return true;
    const n = A.S.n, id = String(el.dataset.id || '').toLowerCase(), k = Number(el.value); if (el.value === '' || !Number.isInteger(k)) return true;
    const c = el.dataset.card === '1' ? cardOf(h, id, el.dataset.state) : null;
    if (c && typeof P()?.press === 'function' && c.codes[k]) { if (!openK(c, k, n)) return true; void Promise.resolve(P().press(h, n, c, k)).catch(()=>{}).finally(()=>redraw(h)); return true; }
    const x = A.C(h, n)?.map.get(id), vs = x ? x.t.v.filter(A.canV) : [], to = c ? c.codes[k]?.id : vs[k]?.id;
    if (to && vs.some(v=>v.id === to)) A.action('lkbTone', {dataset:{id, to}}, h);
    return true;
  }
  // Ctrl+Z: one step back; Ctrl+Y or Ctrl+Shift+Z: forward again (not while typing, not under a window)
  function key(ev, h) {
    const A = api(); if (!A || !(ev.ctrlKey || ev.metaKey) || ev.altKey) return false;
    const k = String(ev.key || '').toLowerCase(); if (k !== 'z' && k !== 'y') return false;
    const tg = ev.target; if (/^(INPUT|TEXTAREA|SELECT)$/.test(tg?.tagName || '') || tg?.isContentEditable || W()?.isOpen?.() || document.getElementById('ask-box')) return false;
    ev.preventDefault?.(); A.action(k === 'y' || ev.shiftKey ? 'lkbRedo' : 'lkbUndo', {dataset:{}}, h); return true;
  }
  function after(root, h) {
    const A = api(); if (A && A.S.slot && !String(A.S.slot).startsWith('tt:')) S.last = A.S.slot;
  }
  window.NpcLook = Object.freeze({build, action, input, key, after, verMenu, roomBox, _state:S});
})();
