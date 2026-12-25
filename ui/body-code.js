'use strict';
// 2026-12-16 Body codes (Trial; the owner: "we can add body codes for us and also should support Save Garage", "add with it the
// hairs beards tattoos"). A body as one line of text: ours is made and read here, the other tool's is only read (2026-12-24, the
// owner: "Only they can paste, but people they can't copy. Only they can copy XO codes"):
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
//
//   XOBODY1-…   our own. Short (a body with all 35 sliders set is 65 characters, where the other one needs 322), holds for whom
//               it was made and, when wanted, the hair and beard, the tattoos and a name, and knows when it was typed wrong.
//               AXBODY1- until 2.2.1: the very same letters behind it, read as before.
//   SGBODY1-…   Save Garage's (by NotHGM, GPL-3.0, https://github.com/NotHGM/save-garage): the 8 hex digits of each slider's
//               piece, joined by '.', in its table's order. The body only. Read as strictly as Save Garage reads it.
//
// Nothing here knows the page or a save: make() gives text, read() gives plain values that the page's own body functions
// take or refuse; ours() gives our code of any body code, for a copy button. A pasted text is only ever matched and counted, never run and never shown as HTML.
//
// XOBODY1, after the prefix: bits, the highest first, written 5 at a time in Crockford's base 32 (no I, L, O or U, so nothing
// looks like a 1 or a 0; small letters are the same), in groups of 4 with '-':
//   2  for whom (1 Lucia, 2 Jason, 0 not said)      1  a name follows       1  hair follows       1  tattoos follow
//   35 which sliders are set, in the order of ORDER, then 5 for each one set: its amount as 0…20 for −1.0…+1.0
//   hair: 6 which kinds (KINDS), then 32 for each one, its id
//   tattoos: 6 how many less one (1…64), then 32 for each one, its id
//   name: 5 its length in UTF-8 bytes less one (1…32), then the bytes
//   zeros up to a full character, then 15 (3 characters): a check sum over everything before
// ORDER is frozen: it is the meaning of the 35 bits. A table with another slider needs XOBODY2, never a change here.
(() => {
  const ORDER = ('c3f0ff7d e740422f 7bea1930 e52a2d00 fc5db08d fabd7980 8b6ed8a8 3cb669d0 127bfc6a 3d021a99 f40f8855 209f6d73 19e080d1 '
    + '0d1e1e17 fec9c3cd 4267dd15 90dcc65a 1a1d2a69 89082bae 1bf7abf8 472d14af 79e3b7fc 767601ee b9cb66e9 a0247e2d 06ace83b 6dd0c267 '
    + '455c2057 af401fa6 bd8b3095 5cd3731a 6a110f78 e6ddd8d7 7adb761f 1f4b44fb').split(' ');
  const KINDS = ['style', 'colour', 'beard', 'beardColour', 'brows', 'lashes'];
  const ABC = '0123456789ABCDEFGHJKMNPQRSTVWXYZ', HEX8 = /^[0-9a-f]{8}$/, MAX = 4000, NAME = 32, INK = 64;
  const CTRL = /[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]/g;   // never in a name: control and direction marks

  // the page's slider table as {layer: [[amount, kit]]}; only what has the right form
  const sliders = table => (Array.isArray(table) ? table : []).filter(s => s && HEX8.test(s.id) && Array.isArray(s.opts))
    .map(s => ({id: s.id, opts: s.opts.filter(o => Array.isArray(o) && typeof o[0] === 'number' && o[0] >= -1 && o[0] <= 1 && HEX8.test(o[1]))}));

  class Out {
    constructor() { this.b = []; }
    put(v, n) { for (let i = n - 1; i >= 0; i--) this.b.push(Math.floor(v / 2 ** i) % 2); }
  }
  class In {
    constructor(b) { this.b = b; this.at = 0; }
    get(n) { if (this.at + n > this.b.length) throw new RangeError('short'); let v = 0; while (n--) v = v * 2 + this.b[this.at++]; return v; }
  }
  // CRC-15 (polynomial 0x4599) over the bits, from all ones: every slip of one character, and every two swapped neighbours, shows
  function sum(bits) {
    let c = 0x7fff;
    for (const x of bits) { const t = ((c >> 14) & 1) ^ x; c = (c << 1) & 0x7fff; if (t) c ^= 0x4599; }
    return c;
  }
  const cleanName = s => String(s ?? '').replace(CTRL, ' ').replace(/\s+/g, ' ').trim();
  function nameBytes(s) {                       // at most 32 bytes, never half a character
    let out = new Uint8Array(0);
    for (const ch of cleanName(s)) {
      const n = new TextEncoder().encode(ch), j = new Uint8Array(out.length + n.length);
      if (j.length > NAME) break;
      j.set(out); j.set(n, out.length); out = j;
    }
    return new TextEncoder().encode(new TextDecoder().decode(out).trim());
  }

  // body: {shape: {layer: kit}, who: 0 (Lucia), 1 (Jason) or null, hair: {kind: id} or null, tattoos: [id] (the first 64), name:
  // text}. '' when nothing is in it, or when a slider has a value this format cannot hold
  function make(body, table) {
    const shape = body?.shape || {}, T = new Map(sliders(table).map(s => [s.id, s])), o = new Out(), set = [];
    for (const [layer, kit] of Object.entries(shape)) {
      if (!kit) continue;
      const i = ORDER.indexOf(layer), hit = T.get(layer)?.opts.find(x => x[1] === kit), a = hit ? Math.round(hit[0] * 10) + 10 : -1;
      if (i < 0 || a < 0 || Math.abs(hit[0] * 10 + 10 - a) > 1e-6) return '';
      set[i] = a;
    }
    const hair = KINDS.filter(k => HEX8.test(body?.hair?.[k] || '')), name = nameBytes(body?.name);
    const ink = [...new Set(Array.isArray(body?.tattoos) ? body.tattoos : [])].filter(x => HEX8.test(x)).slice(0, INK);
    if (!set.some(x => x !== undefined) && !hair.length && !ink.length) return '';
    o.put(body?.who === 0 ? 1 : body?.who === 1 ? 2 : 0, 2); o.put(name.length ? 1 : 0, 1); o.put(hair.length ? 1 : 0, 1); o.put(ink.length ? 1 : 0, 1);
    for (let i = 0; i < ORDER.length; i++) o.put(set[i] === undefined ? 0 : 1, 1);
    for (let i = 0; i < ORDER.length; i++) if (set[i] !== undefined) o.put(set[i], 5);
    if (hair.length) { for (const k of KINDS) o.put(hair.includes(k) ? 1 : 0, 1); for (const k of hair) o.put(parseInt(body.hair[k], 16), 32); }
    if (ink.length) { o.put(ink.length - 1, 6); for (const x of ink) o.put(parseInt(x, 16), 32); }
    if (name.length) { o.put(name.length - 1, 5); for (const x of name) o.put(x, 8); }
    while (o.b.length % 5) o.b.push(0);
    o.put(sum(o.b), 15);
    let t = '';
    for (let i = 0; i < o.b.length; i += 5) t += ABC[o.b[i] * 16 + o.b[i + 1] * 8 + o.b[i + 2] * 4 + o.b[i + 3] * 2 + o.b[i + 4]];
    return 'XOBODY1-' + t.match(/.{1,4}/g).join('-');
  }
  function readOwn(text, table) {
    const t = text.toUpperCase().replace(/[\s-]/g, '').replace(/O/g, '0').replace(/[IL]/g, '1'), bits = [];
    for (const ch of t) { const v = ABC.indexOf(ch); if (v < 0) return {error: 'bad'}; for (let i = 4; i >= 0; i--) bits.push((v >> i) & 1); }
    if (bits.length < 15 + 40) return {error: 'bad'};
    const body = bits.slice(0, -15), n = new In(body), out = {kind: 'ax', who: null, shape: {}, hair: null, tattoos: [], name: ''}, id = () => n.get(32).toString(16).padStart(8, '0');
    if (new In(bits.slice(-15)).get(15) !== sum(body)) return {error: 'typo'};
    try {
      const who = n.get(2), named = n.get(1), haired = n.get(1), inked = n.get(1), on = ORDER.map(() => n.get(1)), T = new Map(sliders(table).map(s => [s.id, s]));
      if (who === 3) return {error: 'newer'};
      out.who = who ? who - 1 : null;
      for (let i = 0; i < ORDER.length; i++) {
        if (!on[i]) continue;
        const a = n.get(5), hit = T.get(ORDER[i])?.opts.find(x => Math.round(x[0] * 10) + 10 === a);
        if (!hit) return {error: 'newer'};
        out.shape[ORDER[i]] = hit[1];
      }
      if (haired) { const has = KINDS.filter(() => n.get(1)); if (!has.length) return {error: 'bad'}; out.hair = {}; for (const k of has) out.hair[k] = id(); }
      if (inked) { const many = n.get(6) + 1; for (let i = 0; i < many; i++) out.tattoos.push(id()); if (new Set(out.tattoos).size !== many) return {error: 'bad'}; }
      if (named) { const u = new Uint8Array(n.get(5) + 1); for (let i = 0; i < u.length; i++) u[i] = n.get(8); out.name = cleanName(new TextDecoder('utf-8', {fatal: true}).decode(u)); }
      while (n.at < body.length) if (body.length - n.at >= 5 || n.get(1)) return {error: 'bad'};
    } catch { return {error: 'bad'}; }
    return out;
  }

  const count = shape => Object.values(shape || {}).filter(Boolean).length;
  function readSG(text, table) {                // each piece one the table offers, each slider once; anything else is refused whole
    const T = sliders(table), layer = new Map(T.flatMap(s => s.opts.map(o => [o[1], s.id]))), kits = text.toLowerCase().split('.'), shape = {};
    if (kits.length > T.length) return {error: 'bad'};
    for (const k of kits) { const l = layer.get(k); if (!l) return {error: HEX8.test(k) ? 'newer' : 'bad'}; if (Object.hasOwn(shape, l)) return {error: 'bad'}; shape[l] = k; }
    return {kind: 'sg', who: null, shape, hair: null, tattoos: [], name: ''};
  }
  // A code as it was pasted: alone, in the middle of a message ("my Lucia: `XOBODY1-…` enjoy"), or ours typed by hand with spaces
  // between its groups. With more than one code it is the first. {kind, who, shape, hair, tattoos, name} or {error}: 'none' no body
  // code in it, 'typo' a wrong character or a part missing, 'bad' not a code, 'newer' a slider or value this editor does not know
  function read(text, table) {
    if (typeof text !== 'string') return {error: 'none'};
    const t = text.slice(0, MAX), m = /(AX|X[O0]|SG)BODY(\d{1,3})-/i.exec(t);
    if (!m) return {error: /(?:AX|X[O0]|SG)BODY\d/i.test(t) ? 'bad' : 'none'};
    if (m[2] !== '1') return {error: 'newer'};
    const rest = t.slice(m.index + m[0].length);
    if (m[1].toUpperCase() === 'SG') {           // nothing but the end of a word may follow, or a cut piece would go unseen
      const k = /^([0-9a-f]{8}(?:\.[0-9a-f]{8})*)(?![0-9a-z])(?![.,;:_-]\S)/i.exec(rest);
      return k ? readSG(k[1], table) : {error: 'bad'};
    }
    let sofar = '', said = {error: 'bad'};
    for (const part of rest.trim().split(/\s+/, 80)) {
      const word = /^[0-9a-z-]*/i.exec(part)[0];
      if (!word) break;
      sofar += word;
      const got = readOwn(sofar, table);
      if (got.error !== 'typo' && got.error !== 'bad') return got;
      if (sofar === word || got.error === 'typo') said = got;
      if (word !== part) break;                  // a mark after it: the code ends here
    }
    return said;
  }
  const takes = text => typeof text === 'string' && /(?:AX|X[O0]|SG)BODY\d+-/i.test(text.slice(0, MAX));
  // our code of the body in a text, whichever of the codes it holds; '' for none that can be read
  function ours(text, table) { const r = read(text, table); return r.error ? '' : make(r, table); }

  // ---- 2026-12-24 FOR WHOM (the owner: "it depends if it's for male or female. It will tell us something smart"). NEVER a guess from the
  // numbers: no slider belongs to one of them (this file's maker guessed once, and the code was Jason's). What may say it, in this order:
  // the code itself (ours holds it), the words of the message about this very code, a body we know (the game's, then the players' list
  // below), the other things in the same text (ui/any-piece.js), else nobody: then it goes on the one who is open, and the card says so.
  // Bodies players share (frozen: who and name are inside each code; nothing here names who posted them)
  const PLAYERS = Object.freeze([
    'XOBODY1-8YV1-9FAN-DGED-EGGE-EGF4-FC99-0FGE-89H', 'XOBODY1-8YZZ-ZFTX-C4CG-AAAG-AAAA-AAAA-AAGA-DC98-96F8-AAV0-W',
    'XOBODY1-G0ZZ-YMJR-MMMM-MMMM-MMMM-MMBD-CBDC-5DB', 'XOBODY1-GEZZ-Y9H8-AAAM-MMMM-MMMM-MMMM-GABC-DCZD-T',
    'XOBODY1-8434-DD8V-MMJA-CJMH-GFMM-FCKJ-DQ', 'XOBODY1-MYZZ-Z58H-MCJJ-JJJJ-JJJJ-JJJJ-JJCJ-CCCD-1B57-0919',
    'XOBODY1-M0MR-MS68-CCCC-CC88-8888-CADP-6JV9-0C5T-6GV3-5EHM-P6N4-8', 'XOBODY1-M0WS-YZZR-CEAA-ACAC-AA44-4446-4444-416B-5720-WVCD-5PGX-N7',
    'XOBODY1-G0ZZ-Y020-MMMM-MMMM-JJMM-MM82-RE', 'XOBODY1-MEZZ-Y9Z8-AAAM-MMMM-MMMM-MMMM-M769-6A5E-3E99-GP6T-V5CG-G62V-K441-P6AR-BE5E-S',
    'XOBODY1-MEZZ-YZZR-AAAM-MMMM-MMMM-MMMM-M42A-5222-226A-2C9H-JP2V-H0DN-TQ6R-VNDH-GQ4M-6T']);
  // strong words only: names and words that mean woman / man. Never pronouns, "man", "guy", "bro", "girl", "hombre" or "Mann" alone.
  // (L: no letter may stand right before; E: none right after; a stem takes any ending)
  const L_ = '(?<![\\p{L}\\p{M}])', E_ = '(?![\\p{L}\\p{M}])', STEM = '[\\p{L}\\p{M}]*';
  const word = list => list.map(x => x.endsWith('-') ? L_ + x.slice(0, -1) + STEM : L_ + x + E_).join('|');
  const CJK = list => list.join('|');                                              // (no spaces between words: any place)
  const WORDS = [
    new RegExp([word(['lucia', 'lucía', 'female', 'females', 'woman', 'women', 'womens', "women's", "women’s", 'lady', 'ladies', 'mujer', 'mujeres', 'femenin-', 'mulher', 'mulheres', 'feminin-',
      'frau', 'frauen', 'weiblich-', 'femme', 'femmes', 'féminin-', 'люси-', 'луси-', 'женск-', 'женщин-']), CJK(['露西亚', '露西娅', '卢西亚', '盧西亞', '露西亞', 'ルシア', '루시아', '(?<!彼)女', '여성', '여자', '여캐'])].join('|'), 'iu'),
    new RegExp([word(['jason', 'male', 'males', 'mens', "men's", "men’s", 'masculin-', 'homem', 'homens', 'männlich-', 'männer', 'homme', 'hommes', 'джейсон-', 'мужск-', 'мужчин-']),
      L_ + 'for\\s+men' + E_, L_ + 'para\\s+hombres?' + E_, L_ + 'de\\s+hombres?' + E_, CJK(['杰森', '傑森', 'ジェイソン', '제이슨', '男', '남성', '남자', '남캐'])].join('|'), 'iu')];
  const says = s => { const a = WORDS[0].test(s), b = WORDS[1].test(s); return a && b ? null : a ? 0 : b ? 1 : undefined; };   // (undefined: they say nothing)
  // every code in a text, where it stands: ours and the other tool's of any kind, and the game's numbers, so that the words between two of them are known
  const CODES = /(?<![0-9A-Za-z])(?:(?:XO|X0|SG|AX)[A-Z]{0,8}\d{1,3}[ \t]?-[^\s`'"<>()[\]{}]*|0x[0-9a-f]{8}(?:[0-9a-f]{8})?(?![0-9a-z]))/gi;
  // whom(text, code) -> 0 Lucia, 1 Jason, null: the words between the code before and this one; when they say nothing and no other code
  // follows, the words after it. Both of them named: null. code: the body code as the engine found it ('' the first body code)
  function whom(text, code) {
    if (typeof text !== 'string') return null;
    const t = text.slice(0, 64000), all = [...t.matchAll(CODES)].map(m => ({at: m.index, end: m.index + m[0].length}));
    const key = String(code || '').trim().slice(0, 24), k0 = key ? t.indexOf(key) : -1;
    let i = k0 >= 0 ? all.findIndex(x => x.at <= k0 && k0 < x.end) : -1;
    if (i < 0 && k0 >= 0) { all.push({at: k0, end: k0 + key.length}); all.sort((a, b) => a.at - b.at); i = all.findIndex(x => x.at === k0); }
    if (i < 0) i = all.findIndex(x => /^(?:AX|X[O0]|SG)BODY/i.test(t.slice(x.at, x.at + 8)));
    if (i < 0) return null;
    const before = says(t.slice(i ? all[i - 1].end : 0, all[i].at));
    if (before !== undefined || i < all.length - 1) return before ?? null;
    return says(t.slice(all[i].end)) ?? null;
  }
  // the players' bodies, read with the table of the page: [{who, name, shape}]
  let pCache = null;
  const players = table => { if (pCache?.table === table) return pCache.list; const list = PLAYERS.map(c => read(c, table)).filter(r => !r.error && count(r.shape) && r.who !== null).map(r => ({who: r.who, name: r.name, shape: r.shape}));
    pCache = {table, list}; return list; };
  // known(shape, table, presets [[Lucia's], [Jason's]] of {name, shape}) -> {who, name, why: 'game'|'players'|'near'} or null.
  // The same sliders with the same pieces in any order (at least 4); else nearly the same: 90 % of all the sliders of both equal, at least
  // 6 of them (two different bodies of the game are at most 81 % equal). The game's bodies first, then the players'; of one body that
  // several people have, the first
  function known(shape, table, presets) {
    const s = Object.fromEntries(Object.entries(shape || {}).filter(([, k]) => k)), n = count(s);
    if (n < 4) return null;
    const game = [0, 1].flatMap(w => (Array.isArray(presets?.[w]) ? presets[w] : []).filter(p => p?.shape && p.name).map(p => ({who: w, name: String(p.name), shape: p.shape})));
    const list = [[game, 'game'], [players(table), 'players']];
    const same = b => { const o = Object.entries(b.shape).filter(([, k]) => k); return o.length === n && o.every(([l, k]) => s[l] === k); };
    for (const [L, why] of list) { const b = L.find(same); if (b) return {who: b.who, name: b.name, why}; }
    let best = null;
    for (const [L] of list) for (const b of L) {
      const o = Object.fromEntries(Object.entries(b.shape).filter(([, k]) => k)), keys = new Set([...Object.keys(o), ...Object.keys(s)]), eq = [...keys].filter(l => o[l] === s[l]).length;
      if (eq >= 6 && eq / keys.size >= 0.9 && (!best || eq / keys.size > best.p)) best = {who: b.who, name: b.name, why: 'near', p: eq / keys.size};
    }
    return best && {who: best.who, name: best.name, why: 'near'};
  }
  // whose(r: a read body, text, code, {table, presets}) -> {who: 0 | 1 | null, why: 'code'|'text'|'game'|'players'|'near'|'', name: a body we know}
  function whose(r, text, code, {table = [], presets = []} = {}) {
    const k = r && !r.error ? known(r.shape, table, presets) : null, name = k ? k.name : '';
    if (r?.who === 0 || r?.who === 1) return {who: r.who, why: 'code', name};
    const w = whom(text, code);
    if (w !== null) return {who: w, why: 'text', name};
    return k ? {who: k.who, why: k.why, name} : {who: null, why: '', name: ''};
  }

  const api = Object.freeze({make, ours, read, takes, count, whom, known, whose, PLAYERS, ORDER: Object.freeze(ORDER.slice()), KINDS: Object.freeze(KINDS.slice()), NAME});
  if (typeof window !== 'undefined') window.BodyCode = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
