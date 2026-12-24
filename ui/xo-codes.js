'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2.2.0 XO1, our own share code for clothes (Trial; the owner, 2026-12-22: "where did you get this necklace? ... he can copy the code for
// him and he will share it straight away"). What the page needs of it: making one. engine/xo_codes.py says how a code is built, reads
// it, and makes the very same ones (engine/test_xo_codes.py holds the two against each other); the engine reads every pasted text.
//   XOCodes.make(n, kits, {name, look}) -> 'XO1-L-7K3M-9QX2-RT4', or '' for anything that is not 0..24 pieces [[id, state]] (8 hex
//        each, each piece once) or holds nothing. n 0 Lucia, 1 Jason; look: an id of the Characters page, when it should come along
//        2026-12-23 {parts: [{how: 'bb'|'lp'|'ink'|'cos'|'body', kind, id | kits, whole}], npc: {face, hair, body, outfit, dressed, crowd}}: the whole look
//        as XO2 (hair, eyes, tattoos, the shop's cosmetics, the body sliders, an NPC from IDs)
//   XOCodes.LOOKS: a text that may hold one (what a paste is looked at for)      XOCodes.hash(n, id): a look's number in a code (the demo)
//   XOCodes.any(text): a text that may hold ANY code of ours: these, a car (XOCAR1), car parts (XOPARTS1), a big outfit (XOFIT1), a body
//        (XOBODY1), an NPC (XONPC1), and the AX ones of before 2.2.2 (engine/xo_more.py: only XO codes are given out)
(() => {
  const ABC = '0123456789ABCDEFGHJKMNPQRSTVWXYZ', BASE = '44e21c90', MOST = 24, HEX8 = /^[0-9a-f]{8}$/, NONE = '00000000';
  // never changed (xo_codes.py WAYS): a code names a way of wearing by its number here
  const WAYS = Object.freeze(['1e2f0834', 'cf0f312f', 'd0e9dcbf', '9ed83011', '47dd78c2', '774659a2', 'cb0c56d7', '3e73c25e', '0ca9532a', '1465a09b', '82f8d2cb', 'c6aad2b1', 'd859b1dc', '69b66474', 'fb4bee45']);
  const bytes = s => new TextEncoder().encode(s);
  function crc32(list) { let c = -1; for (const b of list) { c ^= b; for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (c & 1 ? 0xedb88320 : 0); } return (c ^ -1) >>> 0; }
  function crc15(bits) { let c = 0x7fff; for (const x of bits) { const t = ((c >> 14) & 1) ^ x; c = (c << 1) & 0x7fff; if (t) c ^= 0x4599; } return c; }
  // no control characters or angle brackets, one space, at most 32 bytes and never half a letter
  const LINK = /(?:[A-Za-z][A-Za-z0-9+.-]{1,9}:\/+|www\.|(?:javascript|data|vbscript|file):)[^\s]*|[^\s\/]*[A-Za-z0-9]\.(?:com|gg|net|org|io|dev|ly|me|co|app|xyz|ru|tk)(?:[\/:?#][^\s]*)?(?![A-Za-z0-9])/gi;
  function cleanName(s) {
    const text = String(typeof s === 'string' ? s : '').replace(/[\u200b-\u200f\u2060\ufeff]/g, '').replace(/[\u0000-\u001f\u007f-\u009f<>`\u2028\u2029]/g, ' ').replace(LINK, ' ').replace(/\s+/g, ' ').trim();   // (2026-12-23 no address in a name)
    let out = '', n = 0;
    for (const ch of text) { if (/[\ud800-\udfff]/.test(ch) && ch.length === 1) continue; const k = bytes(ch).length; if (n + k > 32) break; out += ch; n += k; }
    return out.trim();
  }
  // 2026-12-23 XO2, the whole look (engine/xo_codes.py says how): what is no clothes comes behind the look, in groups of its kind. NEVER CHANGED:
  const WITHOUT = ['face', 'hair', 'body'];   // NEVER CHANGED (xo_codes.py WITHOUT): MORE 1, 2, 3
  const BB_KINDS = ['style', 'colour', 'beard', 'beardColour', 'brows', 'lashes'], LP_KINDS = ['hair', 'beard', 'brows', 'lashes', 'tattoos', 'skin', 'eyes', 'nails'], HOW_TYPE = {bb:0, lp:1, ink:3, cos:4, body:5};
  const NPC_MOST = [['face', 64], ['hair', 64], ['body', 64], ['outfit', 24]], LP_ID = /^([lj])-([a-z]+)-([0-9a-f]{8}|[0-9a-f]{10})$/, CROWD = /^x_([0-9a-f]{8}|[0-9a-f]{16})_(\d{1,3})$/;
  const hex8 = x => typeof x === 'string' && HEX8.test(x.toLowerCase()) && x.toLowerCase() !== NONE;
  // [[type, [entry]]] of the parts, or null for anything that is not one
  function groups(n, parts, npc) {
    const by = [[], [], [], [], [], [], [], []], seen = new Set();   // (2026-12-23: 7 MORE, 0 = Match body to face)
    if (!Array.isArray(parts) || parts.length > 160) return null;
    for (const x of parts) {
      const how = x && typeof x === 'object' ? x.how : ''; let t, e;
      if (how === 'bb' && BB_KINDS.includes(x.kind) && hex8(x.id)) { t = 0; e = [BB_KINDS.indexOf(x.kind), x.id.toLowerCase()]; }
      else if (how === 'lp' && typeof x.id === 'string' && LP_ID.test(x.id)) { const [, w, kind, tail] = LP_ID.exec(x.id); if (w !== 'lj'[n] || !LP_KINDS.includes(kind) || /^0+$/.test(tail)) return null; t = tail.length === 8 ? 1 : 2; e = [LP_KINDS.indexOf(kind), tail]; }
      else if ((how === 'ink' || how === 'cos') && hex8(x.id)) { t = HOW_TYPE[how]; e = x.id.toLowerCase(); }
      else if (how === 'skin') { t = 7; e = 0; }
      else if (how === 'without' && WITHOUT.includes(x.id)) { t = 7; e = 1 + WITHOUT.indexOf(x.id); }   // (2026-12-23 Take from this NPC)
      else if (how === 'body' && Array.isArray(x.kits) && x.kits.length && x.kits.every(hex8)) { if (by[5].length) return null; t = 5; e = [!!x.whole, [...new Set(x.kits.map(k=>k.toLowerCase()))].sort()]; }
      else return null;
      const key = t + JSON.stringify(e); if (seen.has(key)) return null; seen.add(key); by[t].push(e);
    }
    if (npc != null) {
      if (typeof npc !== 'object') return null;
      const rows = {};
      for (const [g, most] of NPC_MOST) { const got = npc[g] || []; if (!Array.isArray(got) || got.length > most || !got.every(k=>Array.isArray(k) && k.length === 2 && hex8(k[0]) && hex8(k[1]))) return null; rows[g] = got.map(k=>[k[0].toLowerCase(), k[1].toLowerCase()]); }
      let c = typeof npc.crowd === 'string' ? CROWD.exec(npc.crowd) : null; if (c && Number(c[2]) > 127) c = null;
      if (!rows.face.length) return null;   // (an NPC from IDs is its face first)
      by[6].push([!!npc.dressed, rows, c ? [c[1], c[2]] : null]);
    }
    by[7].sort((a, b)=>a - b);
    return by.map((es, t)=>[t, es]).filter(([, es])=>es.length);
  }
  // XOCodes.make: XO1 for clothes and a look, XO2 when parts or an NPC come along (o.parts, o.npc); '' for anything else or too long
  function make(n, kits, o = {}) {
    n = n === 1 ? 1 : 0;
    const rows = (Array.isArray(kits) ? kits : []).map(k=>[String(k?.[0] ?? '').toLowerCase(), String(k?.[1] ?? '').toLowerCase()]), look = typeof o.look === 'string' ? o.look : '';
    const G = (Array.isArray(o.parts) && o.parts.length) || o.npc != null ? groups(n, o.parts || [], o.npc ?? null) : [];
    if (G && G.some(([t])=>t === 7) && !look && o.npc == null) return '';
    const gone = G ? G.filter(([t])=>t === 7).flatMap(([, es])=>es).filter(e=>e > 0).length : 0;
    if (gone && (!look || gone >= WITHOUT.length)) return '';   // (only with a look of the list, never nothing of it)   // (Match body to face only with a look or an NPC)
    if (!G || !Array.isArray(kits) || rows.length > MOST || rows.some(k=>k.some(x=>!HEX8.test(x) || x === NONE)) || new Set(rows.map(k=>k[0])).size !== rows.length || (!rows.length && !look && !G.length)) return '';
    const bits = [], put = (x, k) => { for (let i = k - 1; i >= 0; i--) bits.push(Math.floor(x / 2 ** i) % 2); }, name = bytes(cleanName(o.name));
    put(rows.length, 5); put(name.length ? 1 : 0, 1); put(look ? 1 : 0, 1);
    for (const [id, state] of rows) {
      const w = WAYS.indexOf(state);
      put(parseInt(id, 16), 32); put(state === BASE ? 0 : 1, 1);
      if (state !== BASE) { put(w < 0 ? 15 : w, 4); if (w < 0) put(parseInt(state, 16), 32); }
    }
    if (look) put(crc32(bytes(`${['lucia', 'jason'][n]}/${look}`)), 32);
    if (G.length) {
      let whole = false;
      const L = G.map(([t, es])=>{ if (t !== 5) return [t, es]; whole = es[0][0]; return [5, es[0][1].map(k=>[k])]; });
      const chunks = L.flatMap(([t, es])=>{ const out = []; for (let i = 0; i < es.length; i += 128) out.push([t, es.slice(i, i + 128)]); return out; });
      if (chunks.length > 15) return '';
      put(chunks.length, 4);
      for (const [t, es] of chunks) {
        put(t, 3); put(es.length - 1, 7); if (t === 5) put(whole ? 1 : 0, 1);
        for (const e of es) {
          if (t === 0) { put(e[0], 3); put(parseInt(e[1], 16), 32); }
          else if (t === 1 || t === 2) { put(e[0], 3); put(parseInt(e[1], 16), t === 1 ? 32 : 40); }
          else if (t === 3 || t === 4) put(parseInt(e, 16), 32);
          else if (t === 5) put(parseInt(e[0], 16), 32);
          else if (t === 7) put(e, 4);
          else { const [dressed, R, c] = e; put(dressed ? 1 : 0, 1);
            for (const [g] of NPC_MOST) { put(R[g].length, 7); for (const [id, st] of R[g]) { put(parseInt(id, 16), 32); put(st === BASE ? 0 : 1, 1); if (st !== BASE) put(parseInt(st, 16), 32); } }
            put(c ? 1 : 0, 1); if (c) { put(c[0].length === 16 ? 1 : 0, 1); if (c[0].length === 16) { put(parseInt(c[0].slice(0, 8), 16), 32); put(parseInt(c[0].slice(8), 16), 32); } else put(parseInt(c[0], 16), 32); put(Number(c[1]), 7); } }
        }
      }
    }
    if (name.length) { put(name.length - 1, 5); for (const b of name) put(b, 8); }
    while (bits.length % 5) bits.push(0);
    put(crc15([n, ...bits]), 15);
    let t = '';
    for (let i = 0; i < bits.length; i += 5) t += ABC[parseInt(bits.slice(i, i + 5).join(''), 2)];
    if (t.length > (G.length ? 1580 : 400)) return '';
    return `XO${G.length ? 2 : 1}-${'LJ'[n]}-${t.match(/.{1,4}/g).join('-')}`;
  }
  // (engine/xo_codes.py HEAD, the same slips: a zero for the O, I or l for the 1, a dash left out, dots or two dashes, "-XO1-" in a list)
  const LOOKS = /(?:^|[^A-Za-z0-9/-]|(?:^|\s)-)X[O0][ \t]?[\dIl]{1,3}[ \t]?[-_.\u2010-\u2015\u2212\u00ad\u200b-\u200f\u2060\ufeff]{0,3}[ \t]?[LJ][ \t]?[-_.\u2010-\u2015\u2212\u00ad\u200b-\u200f\u2060\ufeff]{1,3}[ \t]?[0-9A-Za-z]/i;
  const MORE = /(?:^|[^A-Za-z0-9_\/-])_*(?:X[O0][ \t]?(?:CAR|PARTS?|FIT|BODY|NPC)|AX(?:BODY|NPC))[ \t]?[\dIl]{1,3}[ \t]?[-\u2010-\u2015\u2212][ \t]?[0-9A-Za-z]/i;
  const looks = v => LOOKS.test(String(v ?? '').normalize('NFKC')), any = v => looks(v) || MORE.test(String(v ?? '').normalize('NFKC'));
  window.XOCodes = Object.freeze({make, WAYS, any, hash:(n, id)=>crc32(bytes(`${['lucia', 'jason'][n === 1 ? 1 : 0]}/${id}`)), looks, LOOKS});
})();
