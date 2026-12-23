// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// AI Detection (Trial, 2026-12-22): window.DetectCore, the brain of the AI Detection page (contract: briefs DETECT-CONTRACT.md).
// Astra XO, GPL-3.0. Everything runs on this PC in a worker (ui/detect/worker.js); no request leaves it but to our own page server.
//   ready(onProgress?) -> Promise<{version, sets:{faces, clothes, hair, tattoos, weapons, cars, wheels}}>   rejects {code:'detect_load', detail}
//   scan(source, {signal}?) -> Promise<{w, h, ms, faces:[{box, score, front}], parts:[{kind, box, score}]}>
//   match(source, {set, box, kind?, who?, top?, signal?}) -> Promise<{ms, list:[{set, id, who, score, sure, ...}]}>
//   matchMany([{source, box}], {top?, signal?}) -> the faces answer of several pictures of one person together (2026-12-23)
//   free()
// source: ImageBitmap | HTMLCanvasElement; boxes in source pixels. 'sure' comes from measured numbers only (pipeline.js header):
// 'high' = a picture we have, found exactly; the own models' answers stay 'low' (they were not good enough on real game pictures).
(function () {
  if (window.DetectCore) return;
  const SCRIPT = document.currentScript && document.currentScript.src;
  const BASE = new URL('./', SCRIPT || location.href).href;
  const MAX_SIDE = 2048;                  // bigger pictures are made smaller first (boxes are given back in the source's pixels)
  let worker = null, loading = null, seq = 0;
  const waiting = new Map();

  function start() {
    if (worker) return worker;
    worker = new Worker(BASE + 'worker.js');
    worker.onmessage = e => {
      const m = e.data, w = waiting.get(m.id);
      if (!w) return;
      if (m.progress != null) { if (w.onProgress) try { w.onProgress(m.progress, m.what); } catch { /* the page's own */ } return; }
      waiting.delete(m.id);
      if (m.ok) w.resolve(m); else w.reject(m);
    };
    worker.onerror = e => { for (const [, w] of waiting) w.reject({detail: String(e && e.message || 'worker')}); waiting.clear(); };
    return worker;
  }
  function ask(msg, transfer, signal, onProgress) {
    return new Promise((resolve, reject) => {
      const id = ++seq;
      if (signal && signal.aborted) return reject(abortErr());
      waiting.set(id, {resolve, reject, onProgress});
      if (signal) signal.addEventListener('abort', () => { if (waiting.delete(id)) reject(abortErr()); }, {once: true});
      start().postMessage(Object.assign({id}, msg), transfer || []);
    });
  }
  function abortErr() { try { return new DOMException('aborted', 'AbortError'); } catch { const e = new Error('aborted'); e.name = 'AbortError'; return e; } }

  function ready(onProgress) {
    if (!loading) {
      loading = ask({cmd: 'load'}, null, null, onProgress).then(m => ({version: m.version, sets: m.sets, faces: m.faces, finder: m.finder, checks: m.checks, gpuError: m.gpuError}),
        e => { loading = null; throw {code: 'detect_load', detail: e && e.detail || String(e)}; });
    }
    return loading;
  }

  // the source as pixels the worker can take: an ImageBitmap goes as it is (copied, so the page keeps its own), a canvas as its pixels
  async function pixels(source) {
    const w = source.width, h = source.height;
    if (!w || !h) throw {code: 'detect_source', detail: 'empty'};
    const s = Math.min(1, MAX_SIDE / Math.max(w, h)), W = Math.max(1, Math.round(w * s)), H = Math.max(1, Math.round(h * s));
    if (typeof createImageBitmap === 'function' && (s < 1 || !(source instanceof HTMLCanvasElement))) {
      const bm = await createImageBitmap(source, {resizeWidth: W, resizeHeight: H, resizeQuality: 'high'});
      return {msg: {bitmap: bm}, transfer: [bm], s};
    }
    const c = source instanceof HTMLCanvasElement && s === 1 ? source : Object.assign(document.createElement('canvas'), {width: W, height: H});
    const g = c.getContext('2d', {willReadFrequently: true});
    if (c !== source) g.drawImage(source, 0, 0, W, H);
    const d = g.getImageData(0, 0, W, H);
    return {msg: {data: d.data.buffer, width: W, height: H}, transfer: [d.data.buffer], s};
  }

  async function scan(source, o = {}) {
    await ready();
    const p = await pixels(source), m = await ask(Object.assign({cmd: 'scan'}, p.msg), p.transfer, o.signal), r = m.result;
    if (p.s !== 1) {
      const k = 1 / p.s, b = box => box.map(v => Math.round(v * k * 10) / 10);
      r.w = source.width; r.h = source.height;
      r.faces.forEach(f => { f.box = b(f.box); });
      r.parts.forEach(f => { f.box = b(f.box); });
    }
    return r;
  }

  async function match(source, o = {}) {
    await ready();
    const p = await pixels(source), opts = {set: o.set, kind: o.kind, who: o.who, top: o.top};
    if (Array.isArray(o.box) && o.box.length === 4) opts.box = o.box.map(v => Number(v) * p.s);
    const m = await ask(Object.assign({cmd: 'match', opts}, p.msg), p.transfer, o.signal);
    return m.result;
  }

  // 2026-12-23 several pictures of one person: [{source, box}] -> the same answer as match(set 'faces'), from all of them together
  async function matchMany(list, o = {}) {
    await ready();
    const pics = [], transfer = [];
    for (const it of list) { const p = await pixels(it.source); pics.push(Object.assign({box: Array.isArray(it.box) ? it.box.map(v => Number(v) * p.s) : null}, p.msg)); transfer.push(...p.transfer); }
    const m = await ask({cmd: 'matchMany', pics, opts: {who: o.who, top: o.top}}, transfer, o.signal);
    return m.result;
  }
  function free() {
    if (worker) worker.terminate();
    worker = null; loading = null;
    for (const [, w] of waiting) w.reject(abortErr());
    waiting.clear();
  }

  window.DetectCore = {ready, scan, match, matchMany, free};
})();
