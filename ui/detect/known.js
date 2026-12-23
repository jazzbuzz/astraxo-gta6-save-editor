'use strict';
// AI Detection (Trial, 2026-12-22): KNOWN PICTURES. Astra XO, GPL-3.0.
// A screenshot or a copy of a picture that is ours or that the editor shows (clothes, hair, tattoos, outfits, cars, tuning parts,
// wheels, weapons, the NPC face pictures) gives its item at once, with no model: a 64-bit DCT hash of the picture and of its
// centre, and a 4 x 4 colour grid, against ui/detect/known.bin (tools/detect/known.py build). The same steps as known.py
// fingerprint(); the limits (ham, col) come from known.json, measured there (copies resized, JPEG 60, cropped, with a border;
// pictures not in the list: no false hit).
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
(function (root) {
  function area(g, H, W, n) {          // known.py area32(): the mean of the source cells, floor bounds
    const cs = new Float64Array((H + 1) * (W + 1));
    for (let y = 0; y < H; y++) {
      let r = 0;
      for (let x = 0; x < W; x++) { r += g[y * W + x]; cs[(y + 1) * (W + 1) + x + 1] = cs[y * (W + 1) + x + 1] + r; }
    }
    const out = new Float64Array(n * n);
    for (let i = 0; i < n; i++) {
      const y0 = Math.floor(i * H / n), y1 = Math.max(Math.floor((i + 1) * H / n), y0 + 1);
      for (let j = 0; j < n; j++) {
        const x0 = Math.floor(j * W / n), x1 = Math.max(Math.floor((j + 1) * W / n), x0 + 1);
        out[i * n + j] = (cs[y1 * (W + 1) + x1] - cs[y0 * (W + 1) + x1] - cs[y1 * (W + 1) + x0] + cs[y0 * (W + 1) + x0]) / ((y1 - y0) * (x1 - x0));
      }
    }
    return out;
  }
  let D = null;
  function dct() {
    if (!D) { D = new Float64Array(32 * 32); for (let k = 0; k < 32; k++) for (let x = 0; x < 32; x++) D[k * 32 + x] = Math.cos(Math.PI * (2 * x + 1) * k / 64); }
    return D;
  }
  function phash(g, H, W) {             // -> [hi, lo] (32 bits each)
    const a = area(g, H, W, 32), d = dct(), coef = (u, v) => {
      let s = 0;
      for (let y = 0; y < 32; y++) { let r = 0; for (let x = 0; x < 32; x++) r += a[y * 32 + x] * d[v * 32 + x]; s += d[u * 32 + y] * r; }
      return s;
    };
    const v = [];
    for (let u = 0; u < 8; u++) for (let w = 0; w < 8; w++) if (u || w) v.push(coef(u, w));
    v.push(coef(0, 8));
    const srt = v.slice().sort((p, q) => p - q), med = (srt[31] + srt[32]) / 2;
    let hi = 0, lo = 0;
    for (let i = 0; i < 64; i++) { const b = v[i] > med ? 1 : 0; if (i < 32) hi = (hi << 1 | b) >>> 0; else lo = (lo << 1 | b) >>> 0; }
    return [hi, lo];
  }
  const roundEven = x => { const r = Math.round(x); return Math.abs(x % 1) === 0.5 ? 2 * Math.round(x / 2) : r; };   // Python round()
  // img: {data RGBA, width, height}; (x0, y0, w, h): the part to print (whole picture by default)
  function fingerprint(img, x0 = 0, y0 = 0, w = img.width, h = img.height) {
    const g = new Float64Array(w * h), rgb = [new Float64Array(w * h), new Float64Array(w * h), new Float64Array(w * h)];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = ((y0 + y) * img.width + x0 + x) * 4, j = y * w + x, r = img.data[i], gg = img.data[i + 1], b = img.data[i + 2];
      rgb[0][j] = r; rgb[1][j] = gg; rgb[2][j] = b; g[j] = r * 0.299 + gg * 0.587 + b * 0.114;
    }
    const cy = Math.floor(h * 0.1), cx = Math.floor(w * 0.1), ch = Math.max(cy + 1, h - cy) - cy, cw = Math.max(cx + 1, w - cx) - cx;
    const gc = new Float64Array(ch * cw);
    for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) gc[y * cw + x] = g[(cy + y) * w + cx + x];
    const col = [];
    for (let c = 0; c < 3; c++) for (const v of area(rgb[c], h, w, 4)) col.push(roundEven(v));
    return {hash: phash(g, h, w), hashc: phash(gc, ch, cw), col};
  }
  // the query side (known.py query_prints): a plain border cut away, then the hashes of the centre parts and the 2 x 2 colours
  const VARIANTS = [1.0, 0.9, 0.8, 0.7];
  function trimBorder(img, x0, y0, w, h, tol = 12, most = 0.25) {
    const px = (x, y) => { const i = ((y0 + y) * img.width + x0 + x) * 4; return [img.data[i], img.data[i + 1], img.data[i + 2]]; };
    const plain = (pts, ref) => {
      const mn = [255, 255, 255], mx = [0, 0, 0], sm = [0, 0, 0];
      for (const p of pts) for (let c = 0; c < 3; c++) { if (p[c] < mn[c]) mn[c] = p[c]; if (p[c] > mx[c]) mx[c] = p[c]; sm[c] += p[c]; }
      let r = 0, d = 0;
      for (let c = 0; c < 3; c++) { r = Math.max(r, mx[c] - mn[c]); d = Math.max(d, Math.abs(sm[c] / pts.length - ref[c])); }
      return r <= tol && d <= tol;
    };
    const row = (y, l, r) => { const o = []; for (let x = l; x < r; x++) o.push(px(x, y)); return o; };
    const col = (x, t, b) => { const o = []; for (let y = t; y < b; y++) o.push(px(x, y)); return o; };
    let t = 0, b = h, l = 0, r = w, ref = px(0, 0);
    while (t < h * most && plain(row(t, l, r), ref)) t++;
    ref = px(0, h - 1);
    while (h - b < h * most && b - 1 > t && plain(row(b - 1, l, r), ref)) b--;
    ref = px(0, t);
    while (l < w * most && plain(col(l, t, b), ref)) l++;
    ref = px(w - 1, t);
    while (w - r < w * most && r - 1 > l && plain(col(r - 1, t, b), ref)) r--;
    return b - t >= 8 && r - l >= 8 ? [x0 + l, y0 + t, r - l, b - t] : [x0, y0, w, h];
  }
  function queryPrints(img, x0 = 0, y0 = 0, w = img.width, h = img.height) {
    [x0, y0, w, h] = trimBorder(img, x0, y0, w, h);
    const g = new Float64Array(w * h), rgb = [new Float64Array(w * h), new Float64Array(w * h), new Float64Array(w * h)];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = ((y0 + y) * img.width + x0 + x) * 4, j = y * w + x, r = img.data[i], gg = img.data[i + 1], b = img.data[i + 2];
      rgb[0][j] = r; rgb[1][j] = gg; rgb[2][j] = b; g[j] = r * 0.299 + gg * 0.587 + b * 0.114;
    }
    const hashes = VARIANTS.map(f => {
      if (f >= 1) return phash(g, h, w);
      const cy = Math.floor(h * (1 - f) / 2), cx = Math.floor(w * (1 - f) / 2), ch = Math.max(cy + 1, h - cy) - cy, cw = Math.max(cx + 1, w - cx) - cx;
      const gc = new Float64Array(ch * cw);
      for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) gc[y * cw + x] = g[(cy + y) * w + cx + x];
      return phash(gc, ch, cw);
    });
    const c = [];
    for (let k = 0; k < 3; k++) for (const v of area(rgb[k], h, w, 4)) c.push(roundEven(v));
    return {hashes, col2: col2(c, 0)};
  }
  function col2(c, o) {                  // 4 x 4 x 3 (channel-major) -> 2 x 2 x 3
    const out = new Float64Array(12);
    for (let ch = 0; ch < 3; ch++) for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) {
      let s = 0;
      for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) s += c[o + ch * 16 + (2 * i + a) * 4 + 2 * j + b];
      out[ch * 4 + i * 2 + j] = s / 4;
    }
    return out;
  }
  const pop = x => { x -= (x >>> 1) & 0x55555555; x = (x & 0x33333333) + ((x >>> 2) & 0x33333333); return (((x + (x >>> 4)) & 0x0f0f0f0f) * 0x01010101) >>> 24; };

  function loadIndex(meta, buf) {      // known.bin: 'AXKP', v1, count; per print: row u32, hash u64, hashc u64, 48 x u8
    const dv = new DataView(buf), n = dv.getUint32(8, true);
    const row = new Uint32Array(n), h = new Uint32Array(2 * n), hc = new Uint32Array(2 * n), col = new Uint8Array(48 * n);
    for (let i = 0, o = 12; i < n; i++, o += 68) {
      row[i] = dv.getUint32(o, true);
      h[2 * i] = dv.getUint32(o + 8, true); h[2 * i + 1] = dv.getUint32(o + 4, true);         // [hi, lo]
      hc[2 * i] = dv.getUint32(o + 16, true); hc[2 * i + 1] = dv.getUint32(o + 12, true);
      col.set(new Uint8Array(buf, o + 20, 48), 48 * i);
    }
    return {n, row, h, hc, col, rows: meta.rows, ham: meta.ham, colMax: meta.col, hamHigh: meta.ham_high, colHigh: meta.col_high};
  }
  // -> null or {row, kind, id, bits, colour, rivals, entry, twins}; q: queryPrints(); kinds: the kinds allowed (null: any)
  function match(ix, q, kinds) {
    if (!ix.c2) { ix.c2 = new Float64Array(12 * ix.n); for (let i = 0; i < ix.n; i++) ix.c2.set(col2(ix.col, 48 * i), 12 * i); }
    const dist = i => {
      let d = 64;
      for (const h of q.hashes) {
        d = Math.min(d, pop((ix.h[2 * i] ^ h[0]) >>> 0) + pop((ix.h[2 * i + 1] ^ h[1]) >>> 0), pop((ix.hc[2 * i] ^ h[0]) >>> 0) + pop((ix.hc[2 * i + 1] ^ h[1]) >>> 0));
      }
      return d;
    };
    const ok = [];
    let best = -1, bestScore = 1e9, bestD = 0, bestC = 0;
    for (let i = 0; i < ix.n; i++) {
      const e = ix.rows[ix.row[i]];
      if (kinds && !kinds.includes(e.kind)) continue;
      let cd = 0;
      for (let k = 0; k < 12; k++) cd += Math.abs(ix.c2[12 * i + k] - q.col2[k]);
      cd /= 12;
      if (cd > ix.colMax) continue;
      const d = dist(i);
      if (d > ix.ham) continue;
      ok.push(i);
      const s = d + cd / 4;
      if (s < bestScore) { bestScore = s; best = i; bestD = d; bestC = cd; }
    }
    if (best < 0) return null;
    const r = ix.row[best], e = ix.rows[r], other = new Map();
    for (const i of ok) { const f = ix.rows[ix.row[i]]; if (f.kind !== e.kind || f.id !== e.id) other.set(f.kind + ':' + f.id, f); }
    // 'high': very near, no other picture near at all, and not a tuning part (those are one car with a small change: near-twins)
    const high = bestD <= ix.hamHigh && bestC <= ix.colHigh && other.size === 0 && e.kind !== 'carpart';
    return {row: r, kind: e.kind, id: e.id, bits: bestD, colour: bestC, rivals: other.size, entry: e, twins: [...other.values()], sure: high ? 'high' : 'mid'};
  }

  const api = {fingerprint, queryPrints, trimBorder, loadIndex, match, phash, area};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.DetectKnown = api;
})(typeof self !== 'undefined' ? self : this);
