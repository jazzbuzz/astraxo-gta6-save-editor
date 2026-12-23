// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// AI Detection (Trial, 2026-12-22): the page's own small network runner. Astra XO, GPL-3.0.
// Runs ui/detect/models.bin + models.json (made by tools/detect/export_models.py) op by op in plain JavaScript, in a worker:
// no runtime to download, nothing leaves the PC. Exactly the steps of tools/detect/nn.py (the bench), so the page's results
// equal the bench's. Also the picture steps both use (resample: box mean when shrinking, nearest when growing).
// A ready-made ONNX model (after the owner's yes to downloads) runs through onnxruntime-web instead: same inputs and outputs.
// Works as a classic script (window/self.DetectNN) and in node (module.exports) for the parity test.
(function (root) {
  function load(meta, buf) {
    const base = meta.base, models = {};
    for (const name of Object.keys(meta.models)) {
      const m = meta.models[name], W = {};
      for (const op of m.ops) {
        const f32 = off => new Float32Array(buf.slice(base + off, base + off + 4 * op.n));
        if (op.op === 'affine') { W[op.out] = {a: f32(op.a), c: f32(op.c)}; continue; }
        if (op.op === 'prelu') { W[op.out] = {slope: f32(op.slope)}; continue; }
        if (op.op !== 'conv' && op.op !== 'linear') continue;
        const q = new Int8Array(buf, base + op.w[0], op.w[1]);
        const ws = new Float32Array(buf, base + op.ws, op.cout);
        const b = new Float32Array(buf.slice(base + op.b, base + op.b + 4 * op.cout));
        const per = op.w[1] / op.cout, w = new Float32Array(op.w[1]);
        for (let o = 0; o < op.cout; o++) { const s = ws[o]; for (let i = 0; i < per; i++) w[o * per + i] = q[o * per + i] * s; }
        W[op.out] = {w, b};
      }
      models[name] = {m, W};
    }
    return models;
  }

  // x: {d: Float32Array, c, h, w}
  function conv(x, op, w, b) {
    const {k, s, p, g, cout} = op, C = x.c, H = x.h, Wd = x.w;
    const OH = Math.floor((H + 2 * p - k) / s) + 1, OW = Math.floor((Wd + 2 * p - k) / s) + 1;
    const out = new Float32Array(cout * OH * OW), cpg = C / g, opg = cout / g, kk = k * k;
    for (let oc = 0; oc < cout; oc++) {
      const grp = Math.floor(oc / opg), plane = oc * OH * OW, bias = b[oc];
      for (let i = 0; i < OH * OW; i++) out[plane + i] = bias;
      for (let ic = 0; ic < cpg; ic++) {
        const src = (grp * cpg + ic) * H * Wd, wo = (oc * cpg + ic) * kk;
        for (let ky = 0; ky < k; ky++) {
          for (let kx = 0; kx < k; kx++) {
            const wv = w[wo + ky * k + kx];
            if (wv === 0) continue;
            // the output columns whose input column is inside the picture
            const oxa = Math.max(0, Math.ceil((p - kx) / s)), oxb = Math.min(OW - 1, Math.floor((Wd - 1 + p - kx) / s));
            for (let oy = 0; oy < OH; oy++) {
              const iy = oy * s - p + ky;
              if (iy < 0 || iy >= H) continue;
              const row = src + iy * Wd - p + kx, orow = plane + oy * OW;
              for (let ox = oxa; ox <= oxb; ox++) out[orow + ox] += wv * x.d[row + ox * s];
            }
          }
        }
      }
    }
    if (op.relu) for (let i = 0; i < out.length; i++) if (out[i] < 0) out[i] = 0;
    return {d: out, c: cout, h: OH, w: OW};
  }

  function run(model, x) {
    const {m, W} = model, T = {input: x};
    for (const op of m.ops) {
      if (op.op === 'conv') T[op.out] = conv(T[op.in], op, W[op.out].w, W[op.out].b);
      else if (op.op === 'add') {
        const a = T[op.a], b = T[op.b], d = new Float32Array(a.d.length);
        for (let i = 0; i < d.length; i++) { const v = a.d[i] + b.d[i]; d[i] = op.relu && v < 0 ? 0 : v; }
        T[op.out] = {d, c: a.c, h: a.h, w: a.w};
      } else if (op.op === 'up2') {
        const a = T[op.in], H = a.h * 2, Wd = a.w * 2, d = new Float32Array(a.c * H * Wd);
        for (let c = 0; c < a.c; c++) for (let y = 0; y < H; y++) for (let xx = 0; xx < Wd; xx++) d[(c * H + y) * Wd + xx] = a.d[(c * a.h + (y >> 1)) * a.w + (xx >> 1)];
        T[op.out] = {d, c: a.c, h: H, w: Wd};
      } else if (op.op === 'affine' || op.op === 'prelu') {        // per channel (or one for all): x * a + c / x < 0 ? x * slope : x
        const x = T[op.in], d = new Float32Array(x.d.length), plane = x.h * x.w, P = W[op.out];
        for (let c = 0; c < x.c; c++) {
          const k = op.n === 1 ? 0 : c;
          if (op.op === 'affine') { const a = P.a[k], b = P.c[k]; for (let i = c * plane; i < (c + 1) * plane; i++) d[i] = x.d[i] * a + b; }
          else { const sl = P.slope[k]; for (let i = c * plane; i < (c + 1) * plane; i++) { const v = x.d[i]; d[i] = v < 0 ? v * sl : v; } }
        }
        T[op.out] = {d, c: x.c, h: x.h, w: x.w};
      } else if (op.op === 'relu' || op.op === 'sigmoid') {
        const x = T[op.in], d = new Float32Array(x.d.length);
        if (op.op === 'relu') for (let i = 0; i < d.length; i++) d[i] = x.d[i] > 0 ? x.d[i] : 0;
        else for (let i = 0; i < d.length; i++) d[i] = 1 / (1 + Math.exp(-x.d[i]));
        T[op.out] = {d, c: x.c, h: x.h, w: x.w};
      } else if (op.op === 'maxpool') {
        const x = T[op.in], k = op.k, s = op.s, OH = Math.floor((x.h - k) / s) + 1, OW = Math.floor((x.w - k) / s) + 1, d = new Float32Array(x.c * OH * OW);
        for (let c = 0; c < x.c; c++) for (let y = 0; y < OH; y++) for (let xx = 0; xx < OW; xx++) {
          let m = -Infinity;
          for (let a = 0; a < k; a++) for (let b = 0; b < k; b++) { const v = x.d[(c * x.h + y * s + a) * x.w + xx * s + b]; if (v > m) m = v; }
          d[(c * OH + y) * OW + xx] = m;
        }
        T[op.out] = {d, c: x.c, h: OH, w: OW};
      } else if (op.op === 'flatten') {
        const a = T[op.in];
        T[op.out] = {d: a.d, c: a.d.length, h: 1, w: 1};
      } else if (op.op === 'linear') {
        const a = T[op.in], {w, b} = W[op.out], d = new Float32Array(op.cout);
        for (let o = 0; o < op.cout; o++) { let s = b[o]; const r = o * op.cin; for (let i = 0; i < op.cin; i++) s += w[r + i] * a.d[i]; d[o] = s; }
        T[op.out] = {d, c: op.cout, h: 1, w: 1};
      }
    }
    return m.outputs.map(k => T[k]);
  }

  // the part (x0, y0, sw x sh of an RGBA picture {data, width, height}) as ow x oh RGB 0..1, planar [3][oh][ow]: tools/detect/nn.py resample()
  function integral(img) {
    const {width: Wd, height: H, data} = img, cs = new Float64Array((H + 1) * (Wd + 1) * 3), st = (Wd + 1) * 3;
    for (let y = 0; y < H; y++) {
      const r = [0, 0, 0];
      for (let x = 0; x < Wd; x++) {
        const i = (y * Wd + x) * 4, o = (y + 1) * st + (x + 1) * 3;
        for (let c = 0; c < 3; c++) { r[c] += data[i + c] / 255; cs[o + c] = cs[o - st + c] + r[c]; }
      }
    }
    return {cs, st, W: Wd, H};
  }
  function spans(o0, f, n, lim) {
    const lo = new Int32Array(n), hi = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      const a = o0 + i * f, b = o0 + (i + 1) * f;
      let l = Math.ceil(a - 0.5), h = Math.ceil(b - 0.5);
      if (h <= l) { l = Math.floor(a + f / 2); h = l + 1; }
      lo[i] = Math.min(Math.max(l, 0), lim); hi[i] = Math.min(Math.max(h, 0), lim);
    }
    return [lo, hi];
  }
  function resample(I, x0, y0, sw, sh, ow, oh, fill = 0) {
    const out = new Float32Array(3 * ow * oh).fill(fill), {cs, st, W: Wd, H} = I;
    const [r0, r1] = spans(y0, sh / oh, oh, H), [c0, c1] = spans(x0, sw / ow, ow, Wd);
    for (let oy = 0; oy < oh; oy++) {
      if (r1[oy] <= r0[oy]) continue;
      for (let ox = 0; ox < ow; ox++) {
        if (c1[ox] <= c0[ox]) continue;
        const A = r0[oy] * st + c0[ox] * 3, B = r0[oy] * st + c1[ox] * 3, Cc = r1[oy] * st + c0[ox] * 3, D = r1[oy] * st + c1[ox] * 3;
        const area = (r1[oy] - r0[oy]) * (c1[ox] - c0[ox]);
        for (let c = 0; c < 3; c++) out[(c * oh + oy) * ow + ox] = Math.fround((cs[D + c] - cs[B + c] - cs[Cc + c] + cs[A + c]) / area);
      }
    }
    return out;
  }

  const api = {load, run, conv, integral, resample};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.DetectNN = api;
})(typeof self !== 'undefined' ? self : this);
