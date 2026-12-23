// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// AI Detection (Trial, 2026-12-22): the worker behind DetectCore (ui/detect/core.js), so the page never freezes. Astra XO, GPL-3.0.
// Loads its files from its own folder (this editor's page server; nothing from the internet) and answers 'load', 'scan', 'match'.
importScripts('nn.js', 'known.js', 'pipeline.js', 'gpu.js');

const FILES = [['models', 'models.json', 'models.bin'], ['faces', 'faces.json', 'faces.bin'], ['clothes', 'clothes.json', 'clothes.bin'],
  ['known', 'known.json', 'known.bin']];
let S = null;

async function get(name, how) {
  const r = await fetch(name, {cache: 'force-cache', credentials: 'same-origin'});
  if (!r.ok) throw new Error(name + ' ' + r.status);
  return how === 'json' ? r.json() : r.arrayBuffer();
}

function pixels(m) {                     // an ImageBitmap (moved here) or {data, width, height}
  if (m.bitmap) {
    const c = new OffscreenCanvas(m.bitmap.width, m.bitmap.height), g = c.getContext('2d', {willReadFrequently: true});
    g.drawImage(m.bitmap, 0, 0);
    m.bitmap.close();
    return g.getImageData(0, 0, c.width, c.height);
  }
  return {data: new Uint8ClampedArray(m.data), width: m.width, height: m.height};
}

self.onmessage = async e => {
  const m = e.data, reply = x => self.postMessage(Object.assign({id: m.id}, x));
  try {
    if (m.cmd === 'load') {
      if (!S) {
        const files = {};
        let n = 0;
        for (const [key, js, bin] of FILES) {
          files[key] = [await get(js, 'json'), await get(bin, 'bin')];
          reply({progress: ++n / FILES.length, what: key});
        }
        S = DetectPipeline.create(files);
        S.version = 'own-' + String(files.models[0].sha256 || '').slice(0, 8);
        // YuNet on the graphics card when there is WebGPU, after its own check: a fixed pattern through both runners must give the
        // same maps; anything else (no WebGPU, no adapter, a different result): nn.js on the CPU, quietly. (AuraFace was measured
        // and left out, 2026-12-23: SFace is the one way.)
        if (self.navigator && self.navigator.gpu) {
          try {
            const dev = await DetectGPU.device({need: files.models[1].byteLength});
            const yn = await DetectGPU.createNN(dev.device, files.models[0], 'yunet', files.models[1], [3, 640, 640]);
            const x = new Float32Array(3 * 640 * 640);
            for (let i = 0; i < x.length; i++) x[i] = 127.5 + 127.5 * Math.sin(i * 0.013) * Math.cos(i * 0.0007);
            const a = await yn.run(x), b = DetectNN.run(S.models.yunet, {d: x, c: 3, h: 640, w: 640});
            let worst = 0;
            a.forEach((t, k) => { for (let i = 0; i < t.d.length; i++) worst = Math.max(worst, Math.abs(t.d[i] - b[k].d[i]) / (1 + Math.abs(b[k].d[i]))); });
            S.gpuYunetCheck = worst;
            if (worst < 1e-3) S.gpuYunet = yn;
            try {                                // SFace too, the same kind of check on a fixed face-sized pattern
              const sf = await DetectGPU.createNN(dev.device, files.models[0], 'sface', files.models[1], [3, 112, 112]);
              const y = new Float32Array(3 * 112 * 112);
              for (let i = 0; i < y.length; i++) y[i] = 127.5 + 127.5 * Math.sin(i * 0.021) * Math.cos(i * 0.0013);
              const g = (await sf.run(y))[0].d, c = DetectNN.run(S.models.sface, {d: y, c: 3, h: 112, w: 112})[0].d;
              let dot = 0, ng = 0, nc = 0;
              for (let i = 0; i < g.length; i++) { dot += g[i] * c[i]; ng += g[i] * g[i]; nc += c[i] * c[i]; }
              S.gpuSfaceCheck = dot / Math.sqrt(ng * nc);
              if (S.gpuSfaceCheck > 0.9999) S.gpuSface = sf;
            } catch (err) { S.gpuError = 'sface: ' + String(err && err.message || err); }
            if (S.gpuYunet || S.gpuSface) reply({progress: 1, what: 'gpu'}); else dev.device.destroy();
          } catch (err) {
            S.gpuError = String(err && err.message || err);
          }
        }
      }
      return reply({ok: true, version: S.version, sets: DetectPipeline.counts(S), faces: 'sface', finder: S.gpuYunet ? 'gpu' : 'cpu',
        checks: {yunet: S.gpuYunetCheck == null ? null : S.gpuYunetCheck, sface: S.gpuSfaceCheck == null ? null : S.gpuSfaceCheck}, recognizer: S.gpuSface ? 'gpu' : 'cpu', gpuError: S.gpuError || null});
    }
    if (!S) throw new Error('not loaded');
    if (m.cmd === 'matchMany') return reply({ok: true, result: DetectPipeline.matchMany(S, m.pics.map(p => ({img: pixels(p), box: p.box})), m.opts || {})});   // (2026-12-23)
    const img = pixels(m);
    if (m.cmd === 'scan') return reply({ok: true, result: await DetectPipeline.scanAsync(S, img)});
    if (m.cmd === 'match') return reply({ok: true, result: await DetectPipeline.matchAsync(S, img, m.opts || {})});
    throw new Error('unknown ' + m.cmd);
  } catch (err) {
    reply({ok: false, detail: String(err && err.message || err)});
  }
};
