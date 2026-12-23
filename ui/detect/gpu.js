// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// AI Detection (Trial, 2026-12-22, round 2): the graphics-card runner for the face finder YuNet (models.bin, int8). Astra XO by
// JazzBuzz, GPL-3.0. Plain WebGPU compute, written here: no library, no CDN, nothing leaves the PC. Used in the worker only when
// navigator.gpu gives an adapter and the load check (a fixed pattern through this and nn.js) agrees; otherwise nn.js on the CPU.
// (The AuraFace int4 runner of round 2 was measured and left out, 2026-12-23: tools/detect/fusion.py; git history has it.)
// Only core WGSL: no f16, no subgroups (unpack2x16float reads the f16 scales).
(function (root) {
  const WG = 64;
  const ELEM = `
struct P { n: u32, plane: u32, a: u32, c: u32, mode: u32, r0: u32, r1: u32, r2: u32 }
@group(0) @binding(0) var<storage, read> Wt: array<u32>;
@group(0) @binding(1) var<storage, read> X: array<f32>;
@group(0) @binding(2) var<storage, read_write> Y: array<f32>;
@group(0) @binding(3) var<uniform> p: P;
@group(0) @binding(4) var<storage, read> Z: array<f32>;
@compute @workgroup_size(${WG})
fn main(@builtin(global_invocation_id) g: vec3<u32>, @builtin(num_workgroups) nw: vec3<u32>) {
  let i = g.x + g.y * nw.x * ${WG}u;
  if (i >= p.n) { return; }
  let ch = i / p.plane;
  let x = X[i];
  if (p.mode == 0u) { Y[i] = x * bitcast<f32>(Wt[p.a + ch]) + bitcast<f32>(Wt[p.c + ch]); }
  else if (p.mode == 1u) { Y[i] = select(x, x * bitcast<f32>(Wt[p.a + ch]), x < 0.0); }
  else if (p.mode == 2u) { let v = x + Z[i]; Y[i] = select(v, max(v, 0.0), p.r0 == 1u); }
  else if (p.mode == 3u) { Y[i] = max(x, 0.0); }
  else { Y[i] = 1.0 / (1.0 + exp(-x)); }
}`;

  // models.bin ops (int8 weights per output channel, f32 scale and bias; tools/detect/export_models.py / export_onnx.py): YuNet here
  const CONV8 = `
struct P { cin: u32, cout: u32, H: u32, W: u32, OH: u32, OW: u32, k: u32, s: u32, p: u32, g: u32, w: u32, ws: u32, b: u32, n: u32, relu: u32, r1: u32 }
@group(0) @binding(0) var<storage, read> Wt: array<u32>;
@group(0) @binding(1) var<storage, read> X: array<f32>;
@group(0) @binding(2) var<storage, read_write> Y: array<f32>;
@group(0) @binding(3) var<uniform> p: P;
@compute @workgroup_size(${WG})
fn main(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nw: vec3<u32>) {
  let idx = gid.x + gid.y * nw.x * ${WG}u;
  if (idx >= p.n) { return; }
  let plane = p.OH * p.OW;
  let oc = idx / plane; let rem = idx % plane; let oy = rem / p.OW; let ox = rem % p.OW;
  let cpg = p.cin / p.g; let opg = p.cout / p.g; let grp = oc / opg;
  let kk = p.k * p.k;
  var acc = 0.0;
  for (var ic = 0u; ic < cpg; ic++) {
    let ci = grp * cpg + ic;
    for (var ky = 0u; ky < p.k; ky++) {
      let iy = i32(oy * p.s + ky) - i32(p.p);
      if (iy < 0 || iy >= i32(p.H)) { continue; }
      for (var kx = 0u; kx < p.k; kx++) {
        let ix = i32(ox * p.s + kx) - i32(p.p);
        if (ix < 0 || ix >= i32(p.W)) { continue; }
        let e = (oc * cpg + ic) * kk + ky * p.k + kx;
        let q = f32(extractBits(bitcast<i32>(Wt[p.w + e / 4u]), 8u * (e % 4u), 8u));
        acc += q * X[(ci * p.H + u32(iy)) * p.W + u32(ix)];
      }
    }
  }
  var y = acc * bitcast<f32>(Wt[p.ws + oc]) + bitcast<f32>(Wt[p.b + oc]);
  if (p.relu == 1u && y < 0.0) { y = 0.0; }
  Y[idx] = y;
}`;
  // mode 0 maxpool (k, s), 1 up2 (nearest x2)
  const POOL = `
struct P { C: u32, H: u32, W: u32, OH: u32, OW: u32, k: u32, s: u32, n: u32, mode: u32, r0: u32, r1: u32, r2: u32 }
@group(0) @binding(0) var<storage, read> Wt: array<u32>;
@group(0) @binding(1) var<storage, read> X: array<f32>;
@group(0) @binding(2) var<storage, read_write> Y: array<f32>;
@group(0) @binding(3) var<uniform> p: P;
@compute @workgroup_size(${WG})
fn main(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nw: vec3<u32>) {
  let idx = gid.x + gid.y * nw.x * ${WG}u;
  if (idx >= p.n) { if (p.n == 0xffffffffu) { Y[0] = bitcast<f32>(Wt[0]); } return; }   // (Wt used, so the 'auto' layout keeps binding 0)
  let plane = p.OH * p.OW;
  let c = idx / plane; let rem = idx % plane; let oy = rem / p.OW; let ox = rem % p.OW;
  if (p.mode == 1u) { Y[idx] = X[(c * p.H + oy / 2u) * p.W + ox / 2u]; return; }
  var m = -3.4e38;
  for (var a = 0u; a < p.k; a++) { for (var b = 0u; b < p.k; b++) { m = max(m, X[(c * p.H + oy * p.s + a) * p.W + ox * p.s + b]); } }
  Y[idx] = m;
}`;

  function grid(n) {                     // workgroups for n invocations: x up to 65535, the rest in y
    const w = Math.ceil(n / WG);
    return w <= 65535 ? [w, 1] : [65535, Math.ceil(w / 65535)];
  }

  // a models.bin network (int8) on the graphics card, input [c, h, w] fixed; run(x) -> outputs [{d, c, h, w}] like nn.js run()
  async function createNN(device, mm, name, buf, inShape) {
    const m = mm.models[name], base = mm.base;
    const S = GPUBufferUsage.STORAGE, CD = GPUBufferUsage.COPY_DST, CS = GPUBufferUsage.COPY_SRC;
    const wbuf = device.createBuffer({size: Math.ceil(buf.byteLength / 4) * 4, usage: S | CD});
    device.queue.writeBuffer(wbuf, 0, buf, 0, Math.floor(buf.byteLength / 4) * 4);
    const pipe = src => device.createComputePipeline({layout: 'auto', compute: {module: device.createShaderModule({code: src}), entryPoint: 'main'}});
    const P = {conv: pipe(CONV8), pool: pipe(POOL), elem: pipe(ELEM)};
    const shape = {input: inShape}, size = t => shape[t].reduce((a, b) => a * b, 1);
    const bufs = {input: device.createBuffer({size: size('input') * 4, usage: S | CD})};
    const dummy = device.createBuffer({size: 16, usage: S});
    const uni = arr => { const u = device.createBuffer({size: 64, usage: GPUBufferUsage.UNIFORM | CD}); device.queue.writeBuffer(u, 0, new Uint32Array(arr.concat(new Array(16 - arr.length).fill(0)))); return u; };
    const steps = [];
    for (const o of m.ops) {
      let n, pl, u, ins, extra = dummy;
      if (o.op === 'conv') {
        const [c, H, W] = shape[o.in], OH = Math.floor((H + 2 * o.p - o.k) / o.s) + 1, OW = Math.floor((W + 2 * o.p - o.k) / o.s) + 1;
        shape[o.out] = [o.cout, OH, OW]; n = o.cout * OH * OW; pl = P.conv;
        u = uni([o.cin, o.cout, H, W, OH, OW, o.k, o.s, o.p, o.g, (base + o.w[0]) / 4, (base + o.ws) / 4, (base + o.b) / 4, n, o.relu ? 1 : 0]);
        ins = [o.in];
      } else if (o.op === 'maxpool' || o.op === 'up2') {
        const [c, H, W] = shape[o.in], up = o.op === 'up2';
        const OH = up ? 2 * H : Math.floor((H - o.k) / o.s) + 1, OW = up ? 2 * W : Math.floor((W - o.k) / o.s) + 1;
        shape[o.out] = [c, OH, OW]; n = c * OH * OW; pl = P.pool;
        u = uni([c, H, W, OH, OW, o.k || 0, o.s || 0, n, up ? 1 : 0]);
        ins = [o.in];
      } else if (o.op === 'add' || o.op === 'relu' || o.op === 'sigmoid') {
        const s0 = shape[o.in || o.a];
        shape[o.out] = s0.slice(); n = size(o.out); pl = P.elem;
        const plane = s0.length === 3 ? s0[1] * s0[2] : 1;
        u = o.op === 'add' ? uni([n, plane, 0, 0, 2, o.relu ? 1 : 0]) : uni([n, plane, 0, 0, o.op === 'relu' ? 3 : 4]);
        ins = o.op === 'add' ? [o.a, o.b] : [o.in];
      } else if (o.op === 'affine' || o.op === 'prelu') {     // per channel (n === 1: one for all), as nn.js
        const s0 = shape[o.in];
        shape[o.out] = s0.slice(); n = size(o.out); pl = P.elem;
        const plane = o.n === 1 ? n : (s0.length === 3 ? s0[1] * s0[2] : 1);
        u = o.op === 'affine' ? uni([n, plane, (base + o.a) / 4, (base + o.c) / 4, 0]) : uni([n, plane, (base + o.slope) / 4, 0, 1]);
        ins = [o.in];
      } else if (o.op === 'flatten') {                         // the same numbers, another shape: no step
        shape[o.out] = [size(o.in), 1, 1]; bufs[o.out] = bufs[o.in];
        continue;
      } else if (o.op === 'linear') {                          // = a 1 x 1 conv on a 1 x 1 picture (the same int8 rows)
        n = o.cout; shape[o.out] = [o.cout, 1, 1]; pl = P.conv;
        u = uni([o.cin, o.cout, 1, 1, 1, 1, 1, 1, 0, 1, (base + o.w[0]) / 4, (base + o.ws) / 4, (base + o.b) / 4, n, 0]);
        ins = [o.in];
      } else throw new Error('gpu: op ' + o.op);
      bufs[o.out] = device.createBuffer({size: n * 4, usage: S | CS});
      if (o.op === 'add') extra = bufs[ins[1]];
      const entries = [{binding: 0, resource: {buffer: wbuf}}, {binding: 1, resource: {buffer: bufs[ins[0]]}}, {binding: 2, resource: {buffer: bufs[o.out]}},
        {binding: 3, resource: {buffer: u}}];
      if (pl === P.elem) entries.push({binding: 4, resource: {buffer: extra}});
      steps.push({pl, bg: device.createBindGroup({layout: pl.getBindGroupLayout(0), entries}), wg: grid(n)});
    }
    const outs = m.outputs.map(t => ({t, n: size(t), shape: shape[t]}));
    const total = outs.reduce((a, o) => a + o.n, 0), read = device.createBuffer({size: total * 4, usage: GPUBufferUsage.MAP_READ | CD});
    let busy = Promise.resolve();
    async function run1(x) {
      device.queue.writeBuffer(bufs.input, 0, x);
      const enc = device.createCommandEncoder(), pass = enc.beginComputePass();
      for (const s of steps) { pass.setPipeline(s.pl); pass.setBindGroup(0, s.bg); pass.dispatchWorkgroups(s.wg[0], s.wg[1]); }
      pass.end();
      let off = 0;
      for (const o of outs) { enc.copyBufferToBuffer(bufs[o.t], 0, read, off * 4, o.n * 4); off += o.n; }
      device.queue.submit([enc.finish()]);
      await read.mapAsync(GPUMapMode.READ);
      const all = new Float32Array(read.getMappedRange().slice(0));
      read.unmap();
      off = 0;
      return outs.map(o => { const d = all.subarray(off, off + o.n); off += o.n; return {d, c: o.shape[0], h: o.shape[1], w: o.shape[2]}; });
    }
    return {run: x => (busy = busy.then(() => run1(x), () => run1(x)))};
  }

  async function device(opts = {}) {
    if (!root.navigator || !root.navigator.gpu) throw new Error('no webgpu');
    const adapter = await root.navigator.gpu.requestAdapter({powerPreference: opts.power || 'high-performance'});
    if (!adapter) throw new Error('no adapter');
    const need = opts.need || 0;
    if (adapter.limits.maxStorageBufferBindingSize < need || adapter.limits.maxBufferSize < need) throw new Error('buffer limit');
    const dev = await adapter.requestDevice({requiredLimits: {maxStorageBufferBindingSize: Math.max(need, 134217728), maxBufferSize: Math.max(need, 268435456)}});
    return {adapter, device: dev};
  }

  const api = {createNN, device};
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.DetectGPU = api;
})(typeof self !== 'undefined' ? self : this);
