'use strict';
// AI Detection (Trial, 2026-12-22): the steps behind DetectCore (ui/detect/core.js), run in its worker (and in node for the
// tests). Astra XO, GPL-3.0. Data: models.json/.bin (own networks, tools/detect/export_models.py), faces.json/.bin and
// clothes.json/.bin (numbers of the reference pictures, tools/detect/build_ship.py), known.json/.bin (fingerprints of our own
// pictures, tools/detect/known.py). Only numbers ship, never the pictures.
//
// HONEST LIMITS (measured on real game pictures the models never saw; tools/detect/README.md): a picture we have (a screenshot or
// copy of our clothes / hair / tattoo / car / NPC face picture) is found exactly ('high'). The own face and clothes models were
// trained only on 3D renders: on real game pictures their first answer is right about as often as chance, so every model answer
// is 'low' ("not sure") until a measured calibration (calib in faces.json / clothes.json) says otherwise. Never a confident guess.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
(function (root) {
  const NN = root.DetectNN || (typeof require === 'function' ? require('./nn.js') : null);
  const KN = root.DetectKnown || (typeof require === 'function' ? require('./known.js') : null);
  const WHO = ['lucia', 'jason'];
  // set -> the kinds of known pictures that answer it
  const SET_KINDS = {faces: ['face'], clothes: ['clothes', 'style', 'outfit'], hair: ['hair'], tattoos: ['tattoo'], weapons: ['weapon'],
    cars: ['car', 'carpart'], wheels: ['wheel']};
  const KIND_SET = {};
  for (const [s, ks] of Object.entries(SET_KINDS)) for (const k of ks) KIND_SET[k] = s;
  // body places of the contract -> the clothes places that may sit there (clothes_data.py PLACES)
  // (2026-12-22, the page's tester: a jacket box gave swimsuits: one-piece 'whole' pieces only for a 'whole' box; DETECT_WHOLE_OLD: as before)
  const PLACE_OK = {head: ['head', 'ears'], eyewear: ['eyewear'], mask: ['mask'], ears: ['ears'], neck: ['neck'], top: ['top', 'outer'],
    outer: ['outer', 'top'], hands: ['hands'], wrist: ['wrist'], bottom: ['bottom'], shoes: ['shoes'], bag: ['bag'], whole: null};
  if (typeof process !== 'undefined' && process.env && process.env.DETECT_WHOLE_OLD) { PLACE_OK.top.push('whole'); PLACE_OK.bottom.push('whole'); }
  // a box drawn by the user (no kind): its kind from where it sits under the faces of the last scan of the same picture
  function imgKey(img) {
    const d = img.data, n = d.length; let h = img.width * 31 + img.height;
    for (let i = 0; i < 64; i++) h = (h * 33 + d[Math.floor(i * (n - 1) / 63)]) >>> 0;
    return h;
  }
  function guessKind(S, img, box) {
    if (!S.lastScan || S.lastScan.key !== imgKey(img)) return null;
    let best = null, bv = 0.25;
    for (const f of S.lastScan.faces) for (const p of bodyParts(f, img.width, img.height)) {
      const [ax, ay, aw, ah] = box, [px, py, pw, ph] = p.box;
      const iw = Math.max(0, Math.min(ax + aw, px + pw) - Math.max(ax, px)), ih = Math.max(0, Math.min(ay + ah, py + ph) - Math.max(ay, py));
      const iou = iw * ih / (aw * ah + pw * ph - iw * ih);
      if (iou > bv) { bv = iou; best = p.kind; }
    }
    return best;
  }

  function rows8(buf, off, n, dim) {      // n rows of [f32 scale + dim x int8] -> Float32Array n x dim
    const out = new Float32Array(n * dim), dv = new DataView(buf);
    for (let i = 0, o = off; i < n; i++, o += 4 + dim) {
      const s = dv.getFloat32(o, true), q = new Int8Array(buf, o + 4, dim);
      for (let k = 0; k < dim; k++) out[i * dim + k] = q[k] * s;
    }
    return out;
  }

  function create(files) {                // files: {models:[json, buf], faces:[json, buf], clothes:[json, buf], known:[json, buf]}
    const S = {};
    S.models = NN.load(files.models[0], files.models[1]);
    S.mm = files.models[0].models;
    const fj = files.faces[0], fdv = new DataView(files.faces[1]);
    S.faces = parseFaces(fj, files.faces[1]);
    const cj = files.clothes[0], cdv = new DataView(files.clothes[1]);
    S.clothes = {meta: cj, n: cdv.getUint32(8, true), dim: cdv.getUint32(12, true)};
    S.clothes.vec = rows8(files.clothes[1], 16, S.clothes.n, S.clothes.dim);
    S.byStyle = new Map();
    for (const it of cj.items) { if (!S.byStyle.has(it[2])) S.byStyle.set(it[2], []); S.byStyle.get(it[2]).push(it); }
    S.known = KN.loadIndex(files.known[0], files.known[1]);
    return S;
  }

  function parseFaces(fj, buf) {             // faces.bin: the rows, then (a gallery with whitening) 'WHIT' dim, mu, P
    const dv = new DataView(buf), F = {meta: fj, n: dv.getUint32(8, true), views: dv.getUint32(12, true), dim: dv.getUint32(16, true)};
    F.vec = rows8(buf, 20, F.n * F.views, F.dim);
    const o = 20 + F.n * F.views * (4 + F.dim);
    if (buf.byteLength >= o + 8 && dv.getUint32(o, true) === 0x54494857) {        // 'WHIT'
      const d = dv.getUint32(o + 4, true);
      F.mu = new Float32Array(buf.slice(o + 8, o + 8 + 4 * d));
      F.P = new Float32Array(buf.slice(o + 8 + 4 * d, o + 8 + 4 * d + 4 * d * d));
    }
    return F;
  }

  function counts(S) {
    const c = {faces: 0, clothes: S.clothes.meta.items.length, hair: 0, tattoos: 0, weapons: 0, cars: 0, wheels: 0};
    S.faces.meta.groups.forEach((g, i) => { if (S.faces.meta.kind[i] !== 'player') c.faces += g.length; });
    const seen = new Set();
    for (const r of S.known.rows) {
      const s = KIND_SET[r.kind];
      if (s && s !== 'faces' && s !== 'clothes' && !seen.has(r.kind + r.id)) { seen.add(r.kind + r.id); c[s]++; }
    }
    return c;
  }

  // ---------------------------------------------------------------------------------------------------------- the networks
  function prep(planar, n) {             // 0..1 -> (x - 0.5) / 0.5
    for (let i = 0; i < n; i++) planar[i] = (planar[i] - 0.5) / 0.5;
    return planar;
  }
  function embed(model, I, cx, cy, side, size) {   // a square crop -> L2 vector (one pass: the mirror pass doubled the time, 2026-12-22)
    const p = prep(NN.resample(I, cx - side / 2, cy - side / 2, side, side, size, size, 0), 3 * size * size);
    const a = NN.run(model, {d: p, c: 3, h: size, w: size})[0].d, v = new Float32Array(a.length), n = norm(a);
    for (let i = 0; i < v.length; i++) v[i] = a[i] / n;
    return v;
  }
  function norm(a) { if (a.__n) return a.__n; let s = 0; for (const x of a) s += x * x; a.__n = Math.sqrt(s) || 1; return a.__n; }

  function findFaces(S, I, thresh = 0.3) {
    const m = S.mm.finder.input, W = I.W, H = I.H, s = m.long / Math.max(W, H);
    const w2 = Math.max(1, Math.round(W * s)), h2 = Math.max(1, Math.round(H * s));
    const pw = Math.ceil(w2 / m.multiple) * m.multiple, ph = Math.ceil(h2 / m.multiple) * m.multiple;
    const src = NN.resample(I, 0, 0, W, H, w2, h2, 0), x = new Float32Array(3 * pw * ph);
    for (let c = 0; c < 3; c++) for (let y = 0; y < h2; y++) for (let xx = 0; xx < w2; xx++) x[(c * ph + y) * pw + xx] = src[(c * h2 + y) * w2 + xx];
    prep(x, x.length);
    const [heat, size, off] = NN.run(S.models.finder, {d: x, c: 3, h: ph, w: pw});
    const hw = heat.w, hh = heat.h, st = m.stride, out = [];
    const sig = v => 1 / (1 + Math.exp(-v));
    for (let y = 0; y < hh; y++) for (let xx = 0; xx < hw; xx++) {
      const v = sig(heat.d[y * hw + xx]);
      if (v < thresh) continue;
      let peak = true;
      for (let dy = -1; dy <= 1 && peak; dy++) for (let dx = -1; dx <= 1; dx++) {
        const yy = y + dy, x2 = xx + dx;
        if ((dy || dx) && yy >= 0 && yy < hh && x2 >= 0 && x2 < hw && sig(heat.d[yy * hw + x2]) > v) { peak = false; break; }
      }
      if (!peak) continue;
      const side = Math.exp(size.d[y * hw + xx]) * st / s;
      const cx = (xx + off.d[y * hw + xx]) * st / s, cy = (y + off.d[hw * hh + y * hw + xx]) * st / s;
      out.push({box: [cx - side / 2, cy - side / 2, side, side], score: v, front: 0.5});
    }
    out.sort((a, b) => b.score - a.score);
    return out.slice(0, 20);
  }

  // ---------------------------------------------------------------------------------------------------------- ready-made models
  // YuNet (OpenCV Zoo, MIT) finds faces and 5 points; SFace (OpenCV Zoo, Apache-2.0) gives 128 numbers of an upright 112 x 112 crop
  // made from the points. Both run in nn.js (int8, tools/detect/export_onnx.py); the same steps as tools/detect/facepipe.py.
  const TEMPLATE = [[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366], [41.5493, 92.3655], [70.7299, 92.2041]];
  const STRIDES = [8, 16, 32];
  // the part (x0, y0, sw x sh) scaled so its longer side is longSide, run in 640 x 640 tiles (overlap 160): boxes in picture pixels
  function yunetPrep(I, x0, y0, sw, sh, longSide) {
    const s = longSide / Math.max(sw, sh), w2 = Math.max(1, Math.round(sw * s)), h2 = Math.max(1, Math.round(sh * s));
    const src = NN.resample(I, x0, y0, sw, sh, w2, h2, 0), T = 640, step = 480;
    const xs = w2 <= T ? [0] : [], ys = h2 <= T ? [0] : [];
    if (w2 > T) { for (let x = 0; x < w2 - T; x += step) xs.push(x); xs.push(w2 - T); }
    if (h2 > T) { for (let y = 0; y < h2 - T; y += step) ys.push(y); ys.push(h2 - T); }
    const tiles = [];
    for (const ty of ys) for (const tx of xs) {
      const blob = new Float32Array(3 * T * T);
      for (let c = 0; c < 3; c++) {                       // BGR, 0..255
        const sc = 2 - c;
        for (let y = 0; y < Math.min(T, h2 - ty); y++) for (let x = 0; x < Math.min(T, w2 - tx); x++) blob[(c * T + y) * T + x] = src[(sc * h2 + ty + y) * w2 + tx + x] * 255;
      }
      tiles.push({tx, ty, blob});
    }
    return {s, tiles, x0, y0};
  }
  function yunetDecode(pr, results, score) {
    const T = 640, {s, x0, y0} = pr, out = [];
    pr.tiles.forEach(({tx, ty}, ti) => {
      const res = results[ti];
      for (let k = 0; k < 3; k++) {
        const st = STRIDES[k], cls = res[k].d, obj = res[3 + k].d, bb = res[6 + k], kp = res[9 + k], cols = T / st, n = cols * cols;
        for (let i = 0; i < n; i++) {
          const v = Math.sqrt(Math.min(1, Math.max(0, cls[i])) * Math.min(1, Math.max(0, obj[i])));
          if (v < score) continue;
          const c0 = i % cols, r0 = Math.floor(i / cols);
          const cx = (c0 + bb.d[i]) * st, cy = (r0 + bb.d[n + i]) * st, w = Math.exp(bb.d[2 * n + i]) * st, h = Math.exp(bb.d[3 * n + i]) * st;
          const pts = [];
          for (let p = 0; p < 5; p++) pts.push([((c0 + kp.d[(2 * p) * n + i]) * st + tx) / s + x0, ((r0 + kp.d[(2 * p + 1) * n + i]) * st + ty) / s + y0]);
          out.push({box: [(cx - w / 2 + tx) / s + x0, (cy - h / 2 + ty) / s + y0, w / s, h / s], score: v, pts});
        }
      }
    });
    out.sort((a, b) => b.score - a.score);
    const keep = [];
    for (const b of out) { if (keep.every(k => iou(k.box, b.box) <= 0.3)) keep.push(b); if (keep.length >= 50) break; }
    return keep;
  }
  function yunetTiles(S, I, x0, y0, sw, sh, longSide, score) {
    const pr = yunetPrep(I, x0, y0, sw, sh, longSide);
    return yunetDecode(pr, pr.tiles.map(t => NN.run(S.models.yunet, {d: t.blob, c: 3, h: 640, w: 640})), score);
  }
  async function yunetTilesAsync(S, I, x0, y0, sw, sh, longSide, score) {     // YuNet on the graphics card (gpu.js createNN)
    if (!S.gpuYunet) return yunetTiles(S, I, x0, y0, sw, sh, longSide, score);
    const pr = yunetPrep(I, x0, y0, sw, sh, longSide), res = [];
    for (const t of pr.tiles) res.push(await S.gpuYunet.run(t.blob));
    return yunetDecode(pr, res, score);
  }
  function iou(a, b) {
    const iw = Math.max(0, Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0])), ih = Math.max(0, Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]));
    const i = iw * ih, u = a[2] * a[3] + b[2] * b[3] - i;
    return u > 0 ? i / u : 0;
  }
  function similarity(src, dst) {           // the 2-D similarity (scale, turn, shift) taking src nearest to dst: [a, b, tx, ty]
    let mx = 0, my = 0, nx = 0, ny = 0;
    for (let i = 0; i < 5; i++) { mx += src[i][0] / 5; my += src[i][1] / 5; nx += dst[i][0] / 5; ny += dst[i][1] / 5; }
    let sxx = 0, a = 0, b = 0;
    for (let i = 0; i < 5; i++) {
      const x = src[i][0] - mx, y = src[i][1] - my, u = dst[i][0] - nx, v = dst[i][1] - ny;
      sxx += x * x + y * y; a += x * u + y * v; b += x * v - y * u;
    }
    a /= sxx; b /= sxx;
    return [a, b, nx - (a * mx - b * my), ny - (b * mx + a * my)];
  }
  function warpAligned(img, pts, size = 112) {   // the upright crop, RGB 0..255 planar, bilinear, edges clamped (facepipe.warp)
    const [a, b, tx, ty] = similarity(pts, TEMPLATE), det = a * a + b * b, out = new Float32Array(3 * size * size), W = img.width, H = img.height, d = img.data;
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const u = x - tx, v = y - ty;
      let sx = (a * u + b * v) / det, sy = (-b * u + a * v) / det;
      sx = Math.min(Math.max(sx, 0), W - 1); sy = Math.min(Math.max(sy, 0), H - 1);
      const x0 = Math.floor(sx), y0 = Math.floor(sy), x1 = Math.min(x0 + 1, W - 1), y1 = Math.min(y0 + 1, H - 1), fx = sx - x0, fy = sy - y0;
      for (let c = 0; c < 3; c++) {
        const p = (yy, xx) => d[(yy * W + xx) * 4 + c];
        const top = p(y0, x0) * (1 - fx) + p(y0, x1) * fx, bot = p(y1, x0) * (1 - fx) + p(y1, x1) * fx;
        out[(c * size + y) * size + x] = Math.min(255, Math.max(0, Math.floor(top * (1 - fy) + bot * fy + 0.5)));
      }
    }
    return out;
  }
  function sfaceVec(S, crop) {                // SFace of the crop and of its mirror, each L2, summed, L2 (facepipe embed_tta)
    const mir = new Float32Array(crop.length);
    for (let c = 0; c < 3; c++) for (let y = 0; y < 112; y++) for (let x = 0; x < 112; x++) mir[(c * 112 + y) * 112 + x] = crop[(c * 112 + y) * 112 + 111 - x];
    const a = NN.run(S.models.sface, {d: crop, c: 3, h: 112, w: 112})[0].d, b = NN.run(S.models.sface, {d: mir, c: 3, h: 112, w: 112})[0].d;
    const v = new Float32Array(a.length), na = norm(a), nb = norm(b);
    let n = 0;
    for (let i = 0; i < v.length; i++) { v[i] = a[i] / na + b[i] / nb; n += v[i] * v[i]; }
    n = Math.sqrt(n) || 1;
    for (let i = 0; i < v.length; i++) v[i] /= n;
    return v;
  }
  async function sfaceVecAsync(S, crop) {     // the same on the graphics card (worker: S.gpuSface after its load check)
    if (!S.gpuSface) return sfaceVec(S, crop);
    const mir = new Float32Array(crop.length);
    for (let c = 0; c < 3; c++) for (let y = 0; y < 112; y++) for (let x = 0; x < 112; x++) mir[(c * 112 + y) * 112 + x] = crop[(c * 112 + y) * 112 + 111 - x];
    const a = (await S.gpuSface.run(Float32Array.from(crop)))[0].d, b = (await S.gpuSface.run(mir))[0].d;
    const v = new Float32Array(a.length), na = norm(a), nb = norm(b);
    let n = 0;
    for (let i = 0; i < v.length; i++) { v[i] = a[i] / na + b[i] / nb; n += v[i] * v[i]; }
    n = Math.sqrt(n) || 1;
    for (let i = 0; i < v.length; i++) v[i] /= n;
    return v;
  }
  function boxCrop112(I, cx, cy, side) {      // no points found: the square box made 112 x 112 (0..255)
    const p = NN.resample(I, cx - side / 2, cy - side / 2, side, side, 112, 112, 0);
    for (let i = 0; i < p.length; i++) p[i] *= 255;
    return p;
  }

  // the clothes score of a head / eyewear place from which it counts as found (null: never); measured 2026-12-23 (SP helpers/detect2/hat)
  // how much a piece's colour counts against its shape when the clothes are ranked (o.colourW: the bench tries others). 2026-12-23: the
  // styles are ranked again by shape AND colour (before, colour only chose the item inside a style). Measured on the owner's PS5
  // outfit photos, two halves (129 / 124 pieces), exact piece @1 / @5 / @10: 7.0/17.8/27.9 -> 9.3/22.5/27.9 and 4.0/18.5/31.5 ->
  // 6.5/21.0/31.5; colour right @1 29.5 -> 41.1 and 21.8 -> 31.5 (@5 -1.6 in both; kind @1 -0.8 / -2.4). o.rerank false: as before
  const COLOUR_W = 0.5;
  const SEEN_AT = {head: 0.75, eyewear: null};      // head: 0 of 17 photos without a hat over it (highest 0.728), 2 of 11 with
  function bodyParts(face, W, H) {       // where the clothes of the person under a face may be (a first guess; the user can draw)
    const [x, y, f] = face.box, cx = x + f / 2, cy = y + f / 2;
    const clip = (x0, y0, x1, y1) => { x0 = Math.max(0, x0); y0 = Math.max(0, y0); x1 = Math.min(W, x1); y1 = Math.min(H, y1); return x1 - x0 > 4 && y1 - y0 > 4 ? [x0, y0, x1 - x0, y1 - y0] : null; };
    const parts = [['head', cx - 0.75 * f, cy - 0.9 * f, cx + 0.75 * f, cy + 0.55 * f], ['eyewear', cx - 0.5 * f, cy - 0.3 * f, cx + 0.5 * f, cy + 0.1 * f],
      ['neck', cx - 0.6 * f, cy + 0.35 * f, cx + 0.6 * f, cy + 1.1 * f], ['top', cx - 1.6 * f, cy + 0.6 * f, cx + 1.6 * f, cy + 3.4 * f],
      ['bottom', cx - 1.3 * f, cy + 3.1 * f, cx + 1.3 * f, cy + 6.3 * f], ['shoes', cx - 1.3 * f, cy + 6.0 * f, cx + 1.3 * f, cy + 7.4 * f],
      ['whole', cx - 2 * f, cy - 0.9 * f, cx + 2 * f, cy + 7.4 * f]];
    const out = [];
    for (const [kind, ...b] of parts) { const box = clip(...b); if (box) out.push({kind, box, score: Math.round(face.score * 0.5 * 1000) / 1000}); }
    return out;
  }

  // ---------------------------------------------------------------------------------------------------------- the calls
  function scanLong(img) { const L = Math.max(img.width, img.height); return L < 640 ? Math.min(1280, 2 * L) : 960; }
  function scan(S, img, raw) {
    const t0 = Date.now(), I = NN.integral(img);
    let faces;
    if (S.models.yunet) {                       // the ready-made finder (YuNet): its own score, 5 points; front = how even the eyes are
      // the whole picture at 960 px on its longer side (2 tiles for 16:9): it found 95 of 101 labelled faces, as many as 1920 px
      // with 8 tiles (tune half, 2026-12-22); a small picture is made up to 2x bigger. raw: the same, found on the graphics card
      faces = (raw || yunetTiles(S, I, 0, 0, img.width, img.height, scanLong(img), 0.6)).map(f => {
        const [re, le, nose] = f.pts, eye = Math.hypot(le[0] - re[0], le[1] - re[1]) || 1, mid = (re[0] + le[0]) / 2;
        const front = Math.max(0, Math.min(1, 1 - Math.abs(nose[0] - mid) / eye));
        return {box: f.box, score: f.score, front: Math.round(front * 100) / 100, pts: f.pts};
      });
      faces = faces.slice(0, 20);
    } else faces = findFaces(S, I);
    const parts = [];
    S.lastScan = {key: imgKey(img), faces: faces.slice(0, 8)};
    faces.slice(0, 8).forEach((f, i) => { for (const p of bodyParts(f, img.width, img.height)) parts.push(Object.assign(p, {of: i})); });   // of: whose (the face's number)
    // 2026-12-23 (first-time users: "Hat" and "Glasses" on every photo): those two are places measured from the face, not found things.
    // They come with maybe: true (the page: "Look for a hat here"); the clothes match of such a place says seen: true when its first
    // score passes the limit measured on the owner's PS5 outfit photos (SEEN_AT). (Matching every hat place in the scan cost about
    // 2.4 s per face on the CPU, so it is done only when the user opens the place.) Glasses: no safe limit, never seen.
    for (const p of parts) if (p.kind in SEEN_AT) p.maybe = true;
    const k = KN.match(S.known, KN.queryPrints(img), null);
    if (k) parts.unshift({kind: k.kind === 'weapon' ? 'weapon' : k.kind === 'car' || k.kind === 'carpart' ? 'car' : 'whole', box: [0, 0, img.width, img.height], score: 1});
    const r2 = a => a.map(v => Math.round(v * 10) / 10);
    return {w: img.width, h: img.height, ms: Date.now() - t0, faces: faces.map(f => ({box: r2(f.box), score: Math.round(f.score * 1000) / 1000, front: f.front})), parts: parts.map(p => Object.assign({kind: p.kind, box: r2(p.box), score: p.score}, p.of == null ? {} : {of: p.of}, p.maybe ? {maybe: true} : {}))};
  }
  async function scanAsync(S, img) {
    if (!S.gpuYunet || !S.models.yunet) return scan(S, img);
    const t0 = Date.now();
    try {
      const raw = await yunetTilesAsync(S, NN.integral(img), 0, 0, img.width, img.height, scanLong(img), 0.6);
      const r = scan(S, img, raw);
      r.ms = Date.now() - t0;
      return r;
    } catch (e) {
      S.gpuYunet = null;                         // the graphics card failed: the CPU way from now on, quietly
      return scan(S, img);
    }
  }

  function sureOf(calib, score, first, margin = 0) {
    // calib: {high: [score, margin] at which >= 90 % of the TUNE first answers were right, mid: >= 60 %} (calibrate.py) or null:
    // never measured that well. Only the first answer can be more than 'low'.
    if (!calib || !first) return 'low';
    const at = (c, m) => Array.isArray(c) ? score >= c[0] && m >= c[1] : c != null && score >= c;
    if (at(calib.high, margin)) return 'high';
    if (at(calib.mid, margin)) return 'mid';
    return 'low';
  }

  function rankFaces(F, v, faceSeen, o, set, top, t0) {
    const found = faceSeen === null ? undefined : !!faceSeen;   // (2026-12-23) a face seen in the box (null: not asked); none: the page says "No face in this box"
    if (F.P) {                                  // whitening (a gallery that has it): q -> l2n((q - mu) P)
      const d = F.dim, w = new Float32Array(d);
      let n = 0;
      for (let j = 0; j < d; j++) { let acc = 0; for (let i = 0; i < d; i++) acc += (v[i] - F.mu[i]) * F.P[i * d + j]; w[j] = acc; n += acc * acc; }
      n = Math.sqrt(n) || 1;
      for (let j = 0; j < d; j++) w[j] /= n;
      v = w;
    }
    const sims = new Float32Array(F.n);
    for (let g = 0; g < F.n; g++) {
      let best = -2;
      for (let w = 0; w < F.views; w++) { let s = 0; const o2 = (g * F.views + w) * F.dim; for (let i = 0; i < F.dim; i++) s += v[i] * F.vec[o2 + i]; if (s > best) best = s; }
      // story people first when two are close (the owner's wish): a small bonus measured on the TUNE half (faces.json story_bonus)
      sims[g] = best + (F.meta.kind[g] === 'cast' ? (F.meta.story_bonus || 0) : 0);
    }
    let order = Array.from(sims.keys()).sort((a, b) => sims[b] - sims[a]);
    // Lucia or Jason themselves (kind 'player'): said so, never named as an NPC; every NPC answer is then 'low'
    // (also when a player is within 0.05 of the best NPC: some story looks wear Jason's head, kyle_monster for one)
    const pg = order.find(g => F.meta.kind[g] === 'player');
    const player = pg != null && sims[pg] >= sims[order[0]] - (F.meta.player_window || 0.05) ? WHO[F.meta.groups[pg][0][0]] : null;   // (several 'player' groups: 3D head, PS5 photos)
    order = order.filter(g => F.meta.kind[g] !== 'player');
    if (player || F.meta.kind[order[0]] === 'hidden') faceSeen = false;     // (hidden: somebody we do not name, tools/detect/shown.py)
    if ((F.meta.photo_groups || []).includes(order[0])) faceSeen = false;   // one photo as the only reference: not measured, 'low'
    // helper PROOF (2026-12-22): a 3D face is one per game MODEL; where the model has several faces a hit proves the model, not the
    // person: such a look comes with oneFace:false and is never 'sure' (the page says "one of these people")
    if (!F.several) F.several = new Set((F.meta.several_faces || []).map(([w, id]) => w + '/' + id));
    const list = [], margin = sims[order[0]] - sims[order[1]];
    for (const g of order) {
      if (F.meta.kind[g] === 'hidden') continue;
      for (const [w, id] of F.meta.groups[g]) {
        if (o.who != null && o.who !== w) continue;
        const one = !F.several.has(w + '/' + id);
        list.push(Object.assign({set, id, who: w, score: Math.round(sims[g] * 1000) / 1000, sure: faceSeen && one ? sureOf(F.meta.calib, sims[g], g === order[0], margin) : 'low'},
          one ? {} : {oneFace: false}));
      }
      if (list.length >= top) break;
    }
    return Object.assign({ms: Date.now() - t0, list: list.slice(0, top), face: found}, player ? {player} : {}, F.meta.model ? {model: F.meta.model} : {});
  }

  // the face of a box: YuNet inside the box (twice as big) for the 5 points, the upright crop (0..255) or the plain box
  async function faceCrop(S, img, I, o) {
    const W = img.width, H = img.height;
    let [bx, by, bw, bh] = o.box && o.box.length === 4 ? o.box : [0, 0, W, H];
    bx = Math.max(0, Math.floor(bx)); by = Math.max(0, Math.floor(by));
    bw = Math.max(1, Math.min(W - bx, Math.round(bw))); bh = Math.max(1, Math.min(H - by, Math.round(bh)));
    const cx = bx + bw / 2, cy = by + bh / 2, side = Math.max(bw, bh);
    const x0 = Math.max(0, cx - side), y0 = Math.max(0, cy - side), x1 = Math.min(W, cx + side), y1 = Math.min(H, cy + side);
    const d = (await yunetTilesAsync(S, I, x0, y0, x1 - x0, y1 - y0, 640, 0.4)).filter(f => Math.abs(f.box[0] + f.box[2] / 2 - cx) < side / 2 && Math.abs(f.box[1] + f.box[3] / 2 - cy) < side / 2);
    return {crop: d.length ? warpAligned(img, d[0].pts) : boxCrop112(I, cx, cy, side), seen: d.length > 0};
  }

  // match, with the face finder on the graphics card when there is one (SFace itself stays on the CPU: about 50 ms); else match()
  // (the AuraFace way of round 2 was measured and left out, 2026-12-23: tools/detect/fusion.py)
  async function matchAsync(S, img, o) {
    if (o.set !== 'faces' || !(S.gpuYunet || S.gpuSface) || !S.models.sface) return match(S, img, o);
    const t0 = Date.now(), top = Math.max(1, Math.min(50, o.top || 8));
    const W = img.width, H = img.height;
    let [bx, by, bw, bh] = o.box && o.box.length === 4 ? o.box : [0, 0, W, H];
    bx = Math.max(0, Math.floor(bx)); by = Math.max(0, Math.floor(by));
    bw = Math.max(1, Math.min(W - bx, Math.round(bw))); bh = Math.max(1, Math.min(H - by, Math.round(bh)));
    const k = o.known === false ? null : KN.match(S.known, KN.queryPrints(img, bx, by, bw, bh), SET_KINDS.faces);
    if (k) return match(S, img, o);              // a picture we have: the exact way
    try {
      const {crop, seen} = await faceCrop(S, img, NN.integral(img), o);
      return rankFaces(S.faces, await sfaceVecAsync(S, crop), seen, o, 'faces', top, t0);
    } catch (e) {
      S.gpuYunet = null; S.gpuSface = null;                         // a lost device or an error: the CPU finder from now on, quietly
      return match(S, img, o);
    }
  }

  function match(S, img, o) {
    const t0 = Date.now(), set = o.set, top = Math.max(1, Math.min(50, o.top || 8));
    const W = img.width, H = img.height;
    let [bx, by, bw, bh] = o.box && o.box.length === 4 ? o.box : [0, 0, W, H];
    bx = Math.max(0, Math.floor(bx)); by = Math.max(0, Math.floor(by));
    bw = Math.max(1, Math.min(W - bx, Math.round(bw))); bh = Math.max(1, Math.min(H - by, Math.round(bh)));
    // 1. a picture we have: exact
    const k = o.known === false ? null : KN.match(S.known, KN.queryPrints(img, bx, by, bw, bh), SET_KINDS[set] || null);   // known:false: the models alone (the bench)
    if (k) {
      // 'high' only as measured (known.js: very near, no other picture near, not a tuning part); the same picture under more names
      // (twins: a garment's colours drawn alike, one car with a small part changed): all of them, 'mid'
      const sure = k.sure, score = Math.round((1 - k.bits / 64) * 1000) / 1000, list = [];
      for (const e of [k.entry, ...k.twins]) {
        if (e.kind === 'face' && e.looks) for (const [w, id] of e.looks) list.push({set, id, who: WHO.indexOf(w), score, sure, known: true});
        else if (e.kind === 'face') list.push({set, id: e.id, who: null, score, sure, known: true});
        else if (e.kind === 'style') list.push({set, id: e.id, who: null, score, sure, style: true, known: true});
        else list.push(Object.assign({set, id: e.id, who: e.who ? WHO.indexOf(e.who) : null, score, sure, known: true}, e.kind !== set ? {what: e.kind} : {}));
      }
      return {ms: Date.now() - t0, list: list.slice(0, top)};
    }
    const I = NN.integral(img), cx = bx + bw / 2, cy = by + bh / 2, side = Math.max(bw, bh);
    // 2. the own models: candidates, 'low' unless measured
    if (set === 'faces') {
      let v, faceSeen = false;
      if (S.models.sface) {
        // the user's (or the finder's) box, made twice as big, YuNet inside it for the 5 points; none found: the plain box
        const x0 = Math.max(0, cx - side), y0 = Math.max(0, cy - side), x1 = Math.min(W, cx + side), y1 = Math.min(H, cy + side);
        const d = yunetTiles(S, I, x0, y0, x1 - x0, y1 - y0, 640, 0.4).filter(f => Math.abs(f.box[0] + f.box[2] / 2 - cx) < side / 2 && Math.abs(f.box[1] + f.box[3] / 2 - cy) < side / 2);
        v = sfaceVec(S, d.length ? warpAligned(img, d[0].pts) : boxCrop112(I, cx, cy, side));
        faceSeen = d.length > 0;          // no face found in the box (a flat colour, a car): never more than 'low'
      } else {
        const fm = S.mm.face;
        faceSeen = null;                  // (the old own face model looks for no face first)
        v = embed(S.models.face, I, cx, cy, side * (fm.input.crop || 1), fm.input.size);
      }
      return rankFaces(S.faces, v, faceSeen, o, set, top, t0);
    }
    if (set === 'clothes') {
      const kind = o.kind || guessKind(S, img, [bx, by, bw, bh]);
      const v = embed(S.models.clothes, I, cx, cy, side, S.mm.clothes.input.size), Cm = S.clothes, ok = PLACE_OK[kind] || null;
      const sims = [];
      for (let s = 0; s < Cm.n; s++) {
        if (ok && !ok.includes(Cm.meta.place[s])) continue;
        let d = 0;
        for (let i = 0; i < Cm.dim; i++) d += v[i] * Cm.vec[s * Cm.dim + i];
        sims.push([s, d]);
      }
      sims.sort((a, b) => b[1] - a[1]);
      // the colour of the middle half of the box, then per style the item of the nearest colour
      const q = NN.resample(I, cx - bw / 4, cy - bh / 4, bw / 2, bh / 2, 8, 8, 0), mean = [0, 0, 0];
      for (let c = 0; c < 3; c++) { for (let i = 0; i < 64; i++) mean[c] += q[c * 64 + i] * 255; mean[c] /= 64; }
      const list = [];
      // (2026-12-23, first-time users: a man got only Lucia's pieces) no side given: the nearest pieces of EACH side, taken in turn (the
      // styles themselves are made for one body, so one list over both sides can be all of one side)
      // (a hat or glasses place keeps the way its limit SEEN_AT was measured with: colour 0.2, no second ranking)
      const hatty = kind in SEEN_AT, CW = o.colourW != null ? o.colourW : hatty ? 0.2 : COLOUR_W, RR = o.rerank != null ? !!o.rerank : !hatty;
      const bySide = side => {
        const out = [];
        for (const [s, d] of sims) {
          let best = null, bd = 1e9;
          for (const it of S.byStyle.get(s) || []) {
            if (side != null && side !== it[1]) continue;
            const cd = Math.abs(it[3] - mean[0]) + Math.abs(it[4] - mean[1]) + Math.abs(it[5] - mean[2]);
            if (cd < bd) { bd = cd; best = it; }
          }
          if (best) out.push([best, d - bd / 765 * CW, s]);
          if (out.length >= (RR ? 4 * top : top)) break;
        }
        if (RR) { out.sort((x, y) => y[1] - x[1]); out.length = Math.min(out.length, top); }    // (bench: colour counts across styles too)
        return out;
      };
      let rows = o.who != null ? bySide(o.who) : [];
      if (o.who == null) {
        const A = bySide(0), B = bySide(1);
        for (let i = 0; i < Math.max(A.length, B.length); i++) rows.push(...[A[i], B[i]].filter(Boolean).sort((x, y) => y[1] - x[1]));
        rows = rows.slice(0, top);
      }
      for (const [best, score, s] of rows) list.push({set, id: best[0], who: best[1], score: Math.round(score * 1000) / 1000, sure: sureOf(Cm.meta.calib, score, list.length === 0), style: Cm.meta.styles[s]});
      return Object.assign({ms: Date.now() - t0, list}, kind in SEEN_AT ? {seen: SEEN_AT[kind] != null && !!list[0] && list[0].score >= SEEN_AT[kind]} : {});
    }
    return {ms: Date.now() - t0, list: []};        // hair, tattoos, weapons, cars, wheels: only pictures we have (above)
  }

  // the face numbers of a box alone (the same steps as match's SFace way), for measuring several pictures of one person (2026-12-23)
  function faceVec(S, img, o) {
    const W = img.width, H = img.height, I = NN.integral(img);
    let [bx, by, bw, bh] = o.box && o.box.length === 4 ? o.box : [0, 0, W, H];
    bx = Math.max(0, Math.floor(bx)); by = Math.max(0, Math.floor(by));
    bw = Math.max(1, Math.min(W - bx, Math.round(bw))); bh = Math.max(1, Math.min(H - by, Math.round(bh)));
    const cx = bx + bw / 2, cy = by + bh / 2, side = Math.max(bw, bh);
    const x0 = Math.max(0, cx - side), y0 = Math.max(0, cy - side), x1 = Math.min(W, cx + side), y1 = Math.min(H, cy + side);
    const d = yunetTiles(S, I, x0, y0, x1 - x0, y1 - y0, 640, 0.4).filter(f => Math.abs(f.box[0] + f.box[2] / 2 - cx) < side / 2 && Math.abs(f.box[1] + f.box[3] / 2 - cy) < side / 2);
    return {v: Array.from(sfaceVec(S, d.length ? warpAligned(img, d[0].pts) : boxCrop112(I, cx, cy, side))), seen: d.length > 0};
  }
  // 2026-12-23 SEVERAL PICTURES OF ONE PERSON: the mean of their unit face numbers, ranked as one. Measured on BRAIN's real game
  // pictures (hand boxes; SP helpers/detect2/two): one picture against two of the same character, first / five: tune half (31 people)
  // 62.9 / 83.9 -> 74.2 / 96.8, final half (26 people) 63.5 / 80.8 -> 80.8 / 88.5; 'high' with the same line: 18 and 16 right, 0 wrong.
  // 'high' only when a face was seen in every picture. pics: [{img, box}]
  function matchMany(S, pics, o) {
    const t0 = Date.now(), top = Math.max(1, Math.min(50, o.top || 8)), sum = new Float32Array(128);
    let seen = true;
    for (const p of pics) { const f = faceVec(S, p.img, {box: p.box}); seen = seen && f.seen; for (let i = 0; i < f.v.length; i++) sum[i] += f.v[i]; }
    let n = 0;
    for (const x of sum) n += x * x;
    n = Math.sqrt(n) || 1;
    for (let i = 0; i < sum.length; i++) sum[i] /= n;
    return Object.assign(rankFaces(S.faces, sum, seen, o, 'faces', top, t0), {pictures: pics.length});
  }
  const api = {create, counts, scan, scanAsync, match, matchAsync, matchMany, parseFaces, findFaces, embed, faceVec, WHO, SET_KINDS};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.DetectPipeline = api;
})(typeof self !== 'undefined' ? self : this);
