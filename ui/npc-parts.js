// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Astra XO by JazzBuzz, GPL-3.0
'use strict';
// 2026-12-22 Take from this NPC (Trial; the owner was promised: on every NPC of Character Swap one clear choice, "Take from this NPC:
// Face, Hair, Body, Clothes"; players ask for "Raul's hair", "only the face", "her body but my face"). One row of four ticks under the
// picked card, two quick picks ("Everything", "Only the face") and one line in plain words of what will happen. The engine says what
// a person has (engine/characters.py take_parts, in each row of looks(): 'has', 'split', 'why', 'needs', 'alone', 'tone'); what it
// does not have is greyed out with the reason, never offered. Prepare sends the ticks as the change's 'take' (value()); everything
// ticked sends nothing more: the whole look, as before. Hair or clothes alone go in as a barber haircut and as NPC clothes (the
// engine routes them, characters.take_route). ui/characters.js draws it (row) and asks it (value, review, click, clear):
//   window.NpcParts = {row(h, n, look, value) -> html, click(b) -> bool, value(n) -> [parts] | null, clear(n), review(h, n, look) -> text,
//                      line(h, n, look) -> text, has(look) -> [parts], pick(n, look, take), skin(n, look) -> bool (2026-12-23 'skinMatch'),
//                      skinWant(n) -> true | false | null, skinSet(n, v), bodyOwn(n, look) -> bool, skinBox(h, n, ask) -> html}
// h: {esc, lang: () => code, row: the character's row of read() (its 'clothesAlone': why clothes can't go on alone in this save)}. n: 0 Lucia, 1 Jason. Words: ui/npc-parts.locales.js (NPC_PARTS_COPY).
(() => {
  const PARTS = ['face', 'hair', 'body', 'clothes'];
  const S = [{look: null, take: null, said: ''}, {look: null, take: null, said: ''}];      // per character: the look id, the ticks (a Set)
  const K = [null, null];                                                          // per character: Match body to face (true | false; null: not touched)
  const copy = lang => { const T = window.NPC_PARTS_COPY || {}; return T[lang] || T.en || {}; };
  const word = (h, key, vars = {}) => String(copy(h.lang())[key] ?? (window.NPC_PARTS_COPY?.en || {})[key] ?? key)
    .replace(/\{(\w+)\}/g, (m, k) => Object.hasOwn(vars, k) ? String(vars[k]) : m);
  // what the person has: the engine's list; a page without it (an older engine, the demo) reads it from the card's own fields
  const has = l => Array.isArray(l?.has) ? PARTS.filter(p => l.has.includes(p))
    : l ? ['face', ...(l.hair !== false ? ['hair'] : []), ...(l.body !== false ? ['body'] : []), ...(l.clothes ? ['clothes'] : [])] : [];
  const split = l => l?.split !== false;
  const list = (h, parts) => {                                                     // "face and hair", in the user's language
    const names = parts.map(p => word(h, 'p_' + p));
    try { return new Intl.ListFormat(h.lang(), {style: 'long', type: 'conjunction'}).format(names); } catch { return names.join(', '); }
  };
  function state(n, l) {                                                           // the ticks of character n for look l
    const s = S[n];
    if (!l || s.look !== l.id || !s.take) { s.look = l?.id || null; s.take = new Set(has(l)); s.said = ''; }
    return s.take;
  }
  // 2026-12-23 MATCH BODY TO FACE (Trial, engine/look_skin.py; the owner: "you put a face of a black dude, but the body stays white"): with a
  // face of another person and the own body (only the face taken, or a person of the streets, who has no body in the data) a body skin of
  // the face's colour can come too. Only where the engine knows one (row 'skin'; 'skinLike': the closest colour the game has; 'skinTone': its
  // colour). 2026-12-24 (the owner: "when the face is black, the body has to be the same color ... Apply to all"): on by itself for every new face; the
  // switch (K false) keeps the own body colour, until another face comes
  const faceOwnBody = take => take.has('face') && !take.has('body');
  const bodyOwn = (n, l) => !!l && split(l) && faceOwnBody(S[n].look === l.id && S[n].take ? S[n].take : new Set(has(l)));
  const skinOn = (n, l) => K[n] !== false && !!l && l.skin === true && bodyOwn(n, l);
  // why a tick can't be changed now ('' when it can). Every rule here is the engine's (characters._take_of, take_route)
  function why(l, take, p, on, h) {
    const hs = has(l);
    if (!hs.includes(p)) return 'w_' + p + '_' + ((l?.why || {})[p] || 'none');
    if (!split(l)) return 'w_whole';
    const next = new Set(take); if (on) next.delete(p); else next.add(p);
    if (!next.size) return 'w_empty';
    if (l?.needs?.clothes === 'body' && next.has('clothes') && !next.has('body')) return 'w_needsBody';
    if (!next.has('face') && !next.has('body')) {                                  // no person changes: hair or clothes alone
      if (next.has('hair') && !l?.alone?.hair) return 'w_hairAlone';
      if (next.has('clothes') && !(Number(l?.alone?.clothes) > 0)) return 'w_clothesAlone';
      const save = h?.row?.clothesAlone;                                           // this save can't take NPC clothes now (engine read())
      if (next.has('clothes') && save && save !== 'saved_differs') return 'w_save_' + (save === 'not_worn' ? save : 'other');   // (saved_differs: only a
      //                                                                             warning in the line: NPC clothes refuse it for some pieces)
    }
    return '';
  }
  // the one line under the ticks: what will happen, in plain words
  function line(h, n, l) {
    if (!l) return '';
    const take = state(n, l), hs = has(l), got = PARTS.filter(p => take.has(p)), kept = PARTS.filter(p => !take.has(p));
    const name = l.name || '', out = [];
    if (got.length === hs.length) out.push(word(h, 'allOf', {name, parts: list(h, hs)}));
    else if (take.has('face')) out.push(word(h, 'become', {name, parts: list(h, got)}));
    else if (take.has('body')) out.push(word(h, 'get', {name, parts: list(h, got)}));
    else out.push(word(h, got.length === 1 && got[0] === 'hair' ? 'onlyHair' : got.length === 1 ? 'onlyClothes' : 'hairClothes', {name, n: Number(l?.alone?.clothes) || 0}));
    if (kept.length && (take.has('face') || take.has('body'))) out.push(word(h, kept.length === 1 ? 'keepOne' : 'keepMany', {parts: list(h, kept)}));
    if (l.tone && take.has('face') !== take.has('body') && !skinOn(n, l)) out.push(word(h, 'tone'));
    if (take.has('clothes') && !take.has('face') && !take.has('body') && h.row?.clothesAlone === 'saved_differs') out.push(word(h, 'w_save_saved_differs'));
    return out.join(' ');
  }
  const ICON = {                                                                   // small line icons, drawn here (no pictures)
    face: '<circle cx="12" cy="12" r="8"/><circle cx="9" cy="10.5" r="1"/><circle cx="15" cy="10.5" r="1"/><path d="M9 15c1.6 1.4 4.4 1.4 6 0"/>',
    hair: '<path d="M5 15c0-6 3-10 7-10s7 4 7 10"/><path d="M8 15c0-4 1.5-6 4-6s4 2 4 6"/><path d="M5 15v4M19 15v4"/>',
    body: '<circle cx="12" cy="5" r="2.2"/><path d="M12 8v7M7 10.5h10M12 15l-3.5 5M12 15l3.5 5"/>',
    clothes: '<path d="M9 4l-5 3 2 4 2-1v10h8V10l2 1 2-4-5-3c-.5 1.5-1.6 2.3-3 2.3S9.5 5.5 9 4z"/>'
  };
  const svg = p => `<svg class="np-ico" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${ICON[p]}</svg>`;
  function row(h, n, l, value) {
    if (!l) return '';
    const esc = h.esc, hs = has(l);
    state(n, l);
    if (Array.isArray(value)) { const v = value.filter(p => hs.includes(p)); if (v.length) S[n].take = new Set(v); }
    const take = S[n].take;
    S[n].row = l; S[n].h = h;                                                      // (click() gets only the button)
    const ticks = PARTS.map(p => {
      const on = take.has(p), stuck = !hs.includes(p) || !split(l);
      const tip = stuck ? word(h, why(l, take, p, on, h) || 'w_whole') : '';
      return `<button type="button" class="np-tick${on ? ' on' : ''}${hs.includes(p) ? '' : ' np-none'}" id="np-${n}-${p}" data-action="npcParts" data-who="${n}" data-part="${p}" aria-pressed="${on}" ${stuck ? 'disabled' : ''}${tip ? ` title="${esc(tip)}"` : ''}>${svg(p)}<span>${esc(word(h, 't_' + p))}</span></button>`;
    }).join('');
    const greyed = PARTS.filter(p => !hs.includes(p)).map(p => word(h, 'w_' + p + '_' + ((l.why || {})[p] || 'none')));
    const only = split(l) && hs.length > 1;
    const presets = only ? `<span class="np-quick"><button type="button" class="np-chip np-all${take.size === hs.length ? ' on' : ''}" data-action="npcParts" data-who="${n}" data-part="all">${esc(word(h, 'all'))}</button><button type="button" class="np-chip np-face${take.size === 1 && take.has('face') ? ' on' : ''}" data-action="npcParts" data-who="${n}" data-part="faceOnly">${esc(word(h, 'faceOnly'))}</button></span>` : '';
    const sk = !bodyOwn(n, l) ? '' : l.skin === true ? skinBox(h, n, {on: skinOn(n, l), tone: l.skinTone || '', own: h.ownTone || '', like: l.skinLike === true, name: l.name || ''})
      : `<p class="np-skin-row small muted" id="np-skin-no-${n}">${esc(word(h, l.skinSame === true ? 'csSkinSame' : 'csSkinMatchNo'))}</p>`;
    const note = [S[n].said, !split(l) ? word(h, 'w_whole') : '', ...greyed].filter(Boolean);
    return `<fieldset class="np-row" id="np-${n}" data-look="${esc(l.id)}"><legend>${esc(word(h, 'title', {name: l.name || ''}))} <em class="trial-chip">${esc(word(h, 'trial'))}</em></legend><div class="np-ticks" role="group">${ticks}</div>${presets}${sk}<p class="np-line" id="np-line-${n}" role="status">${esc(line(h, n, l))}</p>${note.length ? `<p class="np-why small muted" id="np-why-${n}">${note.map(esc).join(' ')}</p>` : ''}</fieldset>`;
  }
  // the switch with the two colours (the body as it is, the face's) and one line: what is wrong now, or what it does. ask: {on, tone, own
  // (the colour the body has without it), like (the game's closest colour), name}. The same box beside the studio's faces (ui/look-builder.js)
  const lab = hex => {                                                             // a colour as the eye sees it (CIE Lab), for "darker" and "lighter"
    const c = [1, 3, 5].map(i => parseInt(String(hex).slice(i, i + 2), 16) / 255).map(x => x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4));
    const f = [[0.4124, 0.3576, 0.1805, 0.9505], [0.2126, 0.7152, 0.0722, 1], [0.0193, 0.1192, 0.9505, 1.089]].map(r => (r[0] * c[0] + r[1] * c[1] + r[2] * c[2]) / r[3]).map(x => x > 0.008856 ? Math.cbrt(x) : 7.787 * x + 16 / 116);
    return [116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])];
  };
  const HEX6 = /^#[0-9a-f]{6}$/i;
  function far(tone, own) {                                                        // '' when the two colours are about the same, else 'dark' | 'light' (the face's)
    if (!HEX6.test(tone || '') || !HEX6.test(own || '')) return '';
    const a = lab(tone), b = lab(own);
    return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) < 9 ? '' : a[0] < b[0] ? 'dark' : 'light';
  }
  function skinBox(h, n, ask, {id = 'np-skin-' + n, action = 'npcParts'} = {}) {
    const esc = h.esc, gap = ask.on ? '' : far(ask.tone, ask.own), dot = c => HEX6.test(c || '') ? `<i style="--c:${c}"></i>` : '';
    const text = ask.on ? word(h, ask.like ? 'csSkinLike' : 'csSkinOn') : gap ? word(h, gap === 'dark' ? 'csSkinDark' : 'csSkinLight', {name: ask.name || ''}) : word(h, 'csSkinMatchHelp');
    return `<div class="np-skin-row${gap ? ' far' : ''}${ask.on ? ' on' : ''}"><button type="button" class="np-chip np-skin${ask.on ? ' on' : ''}" id="${id}" data-action="${action}" data-who="${n}" data-part="skin" aria-pressed="${ask.on}" title="${esc(word(h, 'csSkinMatchHelp'))}"><span class="np-tones" aria-hidden="true">${dot(ask.on ? ask.tone : ask.own)}${dot(ask.tone)}</span><span>${esc(word(h, 'csSkinMatch'))}</span></button> <em class="trial-chip">${esc(word(h, 'trial'))}</em> <span class="small muted" id="${id}-say">${esc(text)}</span></div>`;
  }
  // a press on one of the row's buttons: true when it was one (the caller draws the page again and counts the change)
  function click(b) {
    const d = b?.dataset || {}, n = Number(d.who);
    if (d.action !== 'npcParts' || !(n in S)) return false;
    const s = S[n], l = s.row, h = s.h;
    const hs = l ? has(l) : [];
    if (!l || !split(l)) return true;
    const take = state(n, l);
    s.said = '';
    if (d.part === 'all') { s.take = new Set(hs); return true; }
    if (d.part === 'faceOnly') { s.take = new Set(['face']); return true; }
    if (d.part === 'skin') { K[n] = skinOn(n, l) ? false : null; return true; }
    if (!PARTS.includes(d.part) || !hs.includes(d.part)) return true;
    const w = why(l, take, d.part, take.has(d.part), h);
    if (w) { s.said = h ? word(h, w) : ''; return true; }                           // the tick stays; the line says why
    if (take.has(d.part)) take.delete(d.part); else take.add(d.part);
    return true;
  }
  // what Prepare sends as the change's 'take': null for everything the person has (the whole look, as before), else the parts
  function value(n, l) {
    const s = S[n];
    if (!s.take || l && l.id !== s.look) return null;
    const hs = l ? has(l) : null;
    const got = PARTS.filter(p => s.take.has(p));
    return hs && got.length === hs.length ? null : got;
  }
  // the Review's line: "Lucia → Andrea: face and hair" (the arrow and name as the card's own line; only the parts)
  function review(h, n, l) {
    const v = value(n, l);
    return [v ? word(h, 'review', {parts: list(h, v)}) : '', l && skinOn(n, l) ? word(h, 'csSkinMatch') : ''].filter(Boolean).join(' · ');
  }
  window.NpcParts = {
    row, click, value, review, has,
    skin: (n, l) => skinOn(n, l),                                                  // what Prepare sends as the change's 'skinMatch'
    skinWant: n => K[n] ?? null, skinSet(n, v) { if (n in S) K[n] = typeof v === 'boolean' ? v : null; }, bodyOwn, skinBox, far,
    line: (h, n, l) => line(h, n, l),
    say: (h, key, vars) => word(h, key, vars),                                       // (its words for the row under it: ui/characters.js mixRow)
    clear(n) { for (const k of n in S ? [n] : [0, 1]) { S[k] = {look: null, take: null, said: ''}; K[k] = null; } },
    // the ticks set from outside (a kept pick, the demo): only parts the person has
    pick(n, l, take) { if (!(n in S) || !l) return false; const v = (take || []).filter(p => has(l).includes(p)); S[n] = {look: l.id, take: new Set(v.length ? v : has(l)), said: ''}; return true; },
    // the person on now, as the engine reads the save (read()'s 'took' {look, name, parts}): "Now: Raul, face and hair"
    now: (h, took) => took && Array.isArray(took.parts) ? word(h, 'now', {name: took.name || '', parts: list(h, PARTS.filter(p => took.parts.includes(p)))}) : '',
    PARTS
  };
})();
