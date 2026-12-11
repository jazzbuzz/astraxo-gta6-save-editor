'use strict';
// Outfit studio's 3D stage (Trial, 2026-12-10). Astra XO, GPL-3.0. Lucia or Jason in 3D, wearing the chosen clothes.
//
// Built on Save Garage by NotHGM (https://github.com/NotHGM/save-garage, GPL-3.0 with the additional terms in
// NOTICE-SaveGarage): its 3D viewer, ui/sg3d/viewer3d.js (v1.56.0, unchanged), draws the body and binds each garment
// to the body's bones by name and hides what other pieces cover (the game's layer masks); the way a look is put
// together here (body, garments by item id, the body's own hair unless strand hair is worn, cull, frame) follows its
// ui/app.js w3dApply. three.js 0.170 and meshoptimizer's decoder (MIT) are in ui/vendor, unchanged. See NOTICE.md.
//
// THE MODELS are Save Garage's, exported from the game's files and hosted at https://savegarage.dev/assets3d/. They
// are never part of this app. Nothing is fetched until the user turns on the switch (Stage3D.switchEl), whose text
// says the models are downloaded from savegarage.dev. The page then asks this editor's own server
// (GET /api/stage3d/..., engine/stage3d.py), which fetches only files the manifest names and checks each one.
//
// Load as a classic script (<script defer src="stage3d.js">): it adds the import map three.js needs before any module
// is loaded. API (window.Stage3D):
//   enabled() / setEnabled(on)       the switch (kept in this browser); 'stage3d-consent' on window when it changes;
//   choice()                         true / false (the user's own choice) or null (never chosen)
//   switchEl({lang})                 a ready switch: <label> with a checkbox and the savegarage.dev text
//   mount(el, {lang, tier, credit, pose})  a stage inside el. tier 'web' (default), 'face' (high-detail body for face and
//                                    hair, normal clothes) or 'hd' (all sharper, about 3x). credit: a source line on the
//                                    stage (default off: sources are in About & credits). pose 'relaxed' (default) | 'rest'
//     .setPose(name)                 'relaxed' (arms down, by code) or 'rest' (the files' own pose, arms out)
//     .setLook(who, pieces)          who 'lucia' | 'jason'; pieces [{item, code, slot}] (item: number or 8 hex digits).
//                                    Resolves {ok, who, shown, missing, similar, seconds, bytes} (latest call wins)
//     .view(name)                    'head', 'hands', 'feet', 'back' or 'full' (a smooth camera move)
//     .dispose()
//   create(opts) -> {on(name, fn), mount(el), setLook, view, setPose, dispose}: the same stage for a page that mounts
//                                    later (ui/outfit-studio.js); words(lang): this file's texts (ui/stage3d.locales.js)
//   thumb(who, piece, size=256)      a picture of one piece alone (see-through webp, blob: URL kept in memory); only
//                                    while the switch is on; drawn one at a time off screen, after an idle moment
//   Events on el (CustomEvent, detail): 'stage3d-loading' {who, done, total}; 'stage3d-ready' {who, shown, missing,
//   similar, seconds, bytes}; 'stage3d-miss' {item, code, slot, reason: 'none' | 'bad' | 'offline'} per piece without a
//   model; 'stage3d-failed' {reason: 'off' | 'webgl' | 'module' | 'offline' | 'blocked' | 'bad'}. After 'failed' the
//   stage hides itself (el gets class s3d-is-failed): the page shows its flat stage. Never an empty or broken view.
(function () {
  if (window.Stage3D) return;
  const SCRIPT = document.currentScript && document.currentScript.src;
  const BASE = new URL('./', SCRIPT || location.href).href;          // the ui folder
  const API = new URL('api/stage3d/', new URL('/', BASE)).href;       // the editor's server
  const KEY = 'astra.stage3d.on';
  const WHO = ['lucia', 'jason'];
  const BYTES_KEEP = 96 << 20;
  // the relaxed stand: the upper arm's direction (x outwards, y down, z forwards), the elbow's bend (inwards,
  // forwards), how far the shoulder drops and the share of the arm's turn the shoulder helpers take; worked out on the
  // files' own skeletons (2026-12-10)
  const POSES = {relaxed: {arm: [0.25, -1, 0.05], fore: [0.08, 0.3], clav: 0, share: 0.5}};

  // ---- the import map three.js's modules need ('three', 'three/addons/'), and viewer3d.js's own path to the
  // meshopt decoder (it sits beside Save Garage's ui/ as ./vendor/...; here it is ../vendor/...), so viewer3d.js
  // stays byte for byte as Save Garage wrote it. Added now, before any module is loaded (an import map added later
  // is ignored by older Chromium).
  (function importMap() {
    const have = [...document.querySelectorAll('script[type="importmap"]')].some(s => /"three"/.test(s.textContent));
    if (have) return;
    const s = document.createElement('script');
    s.type = 'importmap';
    s.dataset.stage3d = '1';
    s.textContent = JSON.stringify({imports: {
      three: BASE + 'vendor/three/build/three.module.min.js',
      'three/addons/': BASE + 'vendor/three/examples/jsm/',
      [BASE + 'sg3d/vendor/meshoptimizer/']: BASE + 'vendor/meshoptimizer/'}});
    (document.head || document.documentElement).append(s);
  })();

  // ---- words (ui/stage3d.locales.js; English when a language or a word is missing)
  function pageLang() {
    try { const l = localStorage.getItem('gta6-save-editor.language'); if (l) return l; } catch { /* storage off */ }
    return document.documentElement.lang || 'en';
  }
  function words(lang) {
    const all = window.STAGE3D_COPY || {}, en = all.en || {};
    return Object.assign({}, en, all[lang || pageLang()] || {});
  }
  const fill = (s, o) => String(s || '').replace(/\{(\w+)\}/g, (m, k) => (k in o ? o[k] : m));

  // ---- the switch
  function enabled() { try { return localStorage.getItem(KEY) === '1'; } catch { return false; } }
  // the user's own choice: true (on), false (turned off), null (never chosen: the page's default decides)
  function choice() { try { const v = localStorage.getItem(KEY); return v === '1' ? true : v === '0' ? false : null; } catch { return null; } }
  function setEnabled(on) {
    try { localStorage.setItem(KEY, on ? '1' : '0'); } catch { /* this page only */ }
    window.dispatchEvent(new CustomEvent('stage3d-consent', {detail: {on: !!on}}));
  }
  function switchEl({lang} = {}) {
    style();
    const W = words(lang), label = document.createElement('label');
    label.className = 's3d-switch';
    const box = document.createElement('input');
    box.type = 'checkbox'; box.setAttribute('role', 'switch'); box.checked = enabled();
    box.addEventListener('change', () => setEnabled(box.checked));
    const knob = document.createElement('span'); knob.className = 's3d-knob'; knob.setAttribute('aria-hidden', 'true');
    const text = document.createElement('span'); text.className = 's3d-switch-text';
    const t1 = document.createElement('b'); t1.textContent = W.switchLabel;
    const t2 = document.createElement('small'); t2.textContent = W.switchNote;
    text.append(t1, t2);
    label.append(box, knob, text);
    return label;
  }

  // ---- styles, once
  function style() {
    if (document.getElementById('s3d-style')) return;
    const s = document.createElement('style');
    s.id = 's3d-style';
    s.textContent = `
.s3d{position:relative;width:100%;height:100%;min-height:320px;overflow:hidden;border-radius:inherit;outline:none;
  background:radial-gradient(120% 85% at 50% 38%,#3a2c52 0%,#1c1430 46%,#0c0818 100%);touch-action:none;user-select:none}
.s3d::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:radial-gradient(130% 100% at 50% 45%,transparent 55%,rgba(4,2,10,.55) 100%)}
.s3d:focus-visible{box-shadow:inset 0 0 0 2px rgba(43,228,240,.7)}
.s3d-canvas{position:absolute;inset:0;opacity:0;transition:opacity .5s ease}
.s3d-canvas canvas{display:block;width:100%!important;height:100%!important;cursor:grab}
.s3d-canvas canvas:active{cursor:grabbing}
.s3d.is-shown .s3d-canvas{opacity:1}
.s3d-veil{position:absolute;inset:0;display:grid;place-items:center;pointer-events:none;transition:opacity .35s ease;z-index:2}
.s3d.is-shown .s3d-veil{opacity:0}
.s3d.is-shown:not(.is-busy) .s3d-veil{visibility:hidden;transition:opacity .35s ease,visibility 0s .35s}
.s3d-ring{width:54px;height:54px;border-radius:50%;border:2px solid rgba(255,255,255,.08);border-top-color:#ff8a55;
  border-right-color:#ff2e88;animation:s3dspin 1s linear infinite}
.s3d-veil p{margin:14px 0 0;font:500 12px/1.4 system-ui,sans-serif;color:rgba(255,245,250,.72);text-align:center}
@keyframes s3dspin{to{transform:rotate(360deg)}}
.s3d-bar{position:absolute;left:0;right:0;bottom:0;height:2px;z-index:3;opacity:0;transition:opacity .3s ease}
.s3d-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#ff2e88,#ff8a55 55%,#2be4f0);
  transition:width .25s ease}
.s3d.is-busy .s3d-bar{opacity:1}
.s3d-views{position:absolute;left:50%;bottom:14px;transform:translateX(-50%);display:flex;flex-wrap:wrap;justify-content:center;gap:6px;z-index:3;box-sizing:border-box;width:max-content;max-width:calc(100% - 16px);
  padding:5px;border-radius:999px;background:rgba(12,8,24,.55);backdrop-filter:blur(10px);
  box-shadow:0 10px 30px -12px rgba(0,0,0,.8),inset 0 0 0 1px rgba(255,255,255,.07);opacity:0;transition:opacity .4s ease}
.s3d.is-shown .s3d-views{opacity:1}
.s3d-views button{all:unset;cursor:pointer;white-space:nowrap;padding:6px 12px;border-radius:999px;font:600 11.5px/1 system-ui,sans-serif;
  letter-spacing:.02em;color:rgba(255,245,250,.82);transition:background .2s ease,color .2s ease}
.s3d-views button:hover{background:rgba(255,255,255,.08);color:#fff}
.s3d-views button:focus-visible{box-shadow:0 0 0 2px rgba(43,228,240,.8)}
.s3d-views button[aria-pressed="true"]{background:linear-gradient(100deg,#ff2e88,#ff7a45);color:#fff}
.s3d-note{position:absolute;right:12px;top:10px;z-index:3;font:500 11px/1.3 system-ui,sans-serif;color:rgba(255,245,250,.6);
  text-align:right;pointer-events:none;max-width:60%}
.s3d-credit{position:absolute;left:12px;top:10px;z-index:3;font:500 10.5px/1.3 system-ui,sans-serif;
  color:rgba(255,245,250,.45);pointer-events:none}
.s3d-hint{position:absolute;left:50%;top:10px;transform:translateX(-50%);z-index:3;font:500 11px/1 system-ui,sans-serif;
  color:rgba(255,245,250,.5);pointer-events:none;transition:opacity .6s ease}
.s3d-hint.is-gone{opacity:0}
.s3d-is-failed > .s3d{display:none}
.s3d-switch{display:inline-flex;align-items:flex-start;gap:10px;cursor:pointer;font:500 13px/1.35 system-ui,sans-serif;color:inherit}
.s3d-switch input{position:absolute;opacity:0;width:1px;height:1px}
.s3d-knob{flex:none;position:relative;width:34px;height:20px;margin-top:1px;border-radius:999px;background:rgba(255,255,255,.16);
  transition:background .2s ease}
.s3d-knob::after{content:"";position:absolute;left:3px;top:3px;width:14px;height:14px;border-radius:50%;background:#fff;
  transition:transform .2s ease}
.s3d-switch input:checked + .s3d-knob{background:linear-gradient(100deg,#ff2e88,#ff7a45)}
.s3d-switch input:checked + .s3d-knob::after{transform:translateX(14px)}
.s3d-switch input:focus-visible + .s3d-knob{box-shadow:0 0 0 2px rgba(43,228,240,.8)}
.s3d-switch-text{display:flex;flex-direction:column;gap:2px}
.s3d-switch-text small{opacity:.7;font-size:11.5px}
@media (prefers-reduced-motion: reduce){.s3d-ring{animation-duration:3s}.s3d-canvas,.s3d-veil{transition:none}}`;
    document.head.append(s);
  }

  // ---- modules, imported the first time a stage is mounted
  let MODS = null;
  function modules() {
    return MODS ||= Promise.all([import('three'), import(BASE + 'sg3d/viewer3d.js')])
      .then(([THREE, V]) => ({THREE, V}))
      .catch(e => { MODS = null; throw Object.assign(new Error('module'), {code: 'module', cause: e}); });
  }

  // ---- the server: the index of a character, and model bytes (kept for this page, newest last)
  const indexes = new Map(), bytesKept = new Map(), indexLoaded = new Map();   // indexLoaded: who -> index, for isSimilar
  let kept = 0;
  function failure(code, extra) { return Object.assign(new Error(code), {code}, extra || {}); }
  // 2026-12-11 review: at most NET.max requests to /api/stage3d at a time. The browser keeps 6 connections to this
  // editor, and the page's own state poll and clicks need the rest (with all 6 busy the page went 'offline' and, after
  // 10 minutes without a state poll, the editor closed itself). Each request has a time limit (NET.ms: the engine's
  // own limit for one download and one read, 120 + 30 s) and keeps its place until its answer is read. A request whose
  // caller gave up (its signal) leaves the queue without being sent. No AbortSignal.any or .timeout needed.
  const NET = {max: 3, ms: 150000};             // the page test sets a short ms
  const netWait = [];
  let netOpen = 0;
  const aborted = () => Object.assign(new Error('aborted'), {name: 'AbortError'});
  function netPlace(signal, first) {
    if (signal && signal.aborted) return Promise.reject(aborted());
    if (netOpen < NET.max) { netOpen++; return Promise.resolve(); }
    return new Promise((resolve, reject) => {
      const w = {resolve, signal, gone: () => { const i = netWait.indexOf(w); if (i >= 0) netWait.splice(i, 1); reject(aborted()); }};
      if (signal) signal.addEventListener('abort', w.gone, {once: true});
      if (first) netWait.unshift(w); else netWait.push(w);
    });
  }
  function netLeave() {
    const w = netWait.shift();
    if (!w) { netOpen--; return; }
    if (w.signal) w.signal.removeEventListener('abort', w.gone);
    w.resolve();                                // the place goes to the next one waiting
  }
  // how: 'json' or 'arrayBuffer' (the answer, read); first: ahead of the others waiting (a body)
  async function api(path, signal, how, first) {
    await netPlace(signal, first);
    const ctl = new AbortController(), stop = () => ctl.abort(), timer = setTimeout(stop, NET.ms);
    if (signal) signal.addEventListener('abort', stop, {once: true});
    try {
      let r;
      try {
        if (signal && signal.aborted) throw aborted();
        r = await fetch(API + path, {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store', signal: ctl.signal});
        if (r.ok) return await r[how]();
      } catch (e) {
        if (signal && signal.aborted) throw aborted();
        if (e && e.name === 'SyntaxError') throw failure('bad');
        throw failure('offline');               // no answer, a broken one, or none within NET.ms
      }
      let code = '';
      try { code = (await r.json()).error || ''; } catch { /* not ours */ }
      throw failure(r.status === 403 ? 'blocked' : /stage3d_(unknown|missing)/.test(code) ? 'none'
        : /stage3d_bad/.test(code) ? 'bad' : 'offline', {status: r.status, error: code});
    } finally {
      clearTimeout(timer);
      if (signal) signal.removeEventListener('abort', stop);
      netLeave();
    }
  }
  async function charIndex(who, signal) {
    if (!indexes.has(who)) {
      const p = api('index/' + who, signal, 'json').then(j => {
        if (!j || j.format !== 'astra-stage3d/1' || j.who !== who || !j.base || !j.items) throw failure('bad');
        indexLoaded.set(who, j);
        return j;
      });
      indexes.set(who, p);
      p.catch(() => indexes.delete(who));
    }
    return indexes.get(who);
  }
  async function bytesOf(file, stats, signal, first) {
    const hit = bytesKept.get(file);
    if (hit) { bytesKept.delete(file); bytesKept.set(file, hit); return hit; }
    const buf = await api('file/' + file, signal, 'arrayBuffer', first);
    stats.bytes += buf.byteLength;
    if (buf.byteLength <= BYTES_KEEP / 4) {
      bytesKept.set(file, buf); kept += buf.byteLength;
      for (const [k, b] of bytesKept) { if (kept <= BYTES_KEEP) break; bytesKept.delete(k); kept -= b.byteLength; }
    }
    return buf;
  }
  // viewer3d.js opens {url} with a plain fetch (no header): the stage fetches the bytes itself (with X-Stage3D) and
  // gives the viewer an ArrayBuffer marked meshopt, which viewer3d's open() takes as is (fetchModel) and parses with
  // the meshopt decoder (parse(buf, {meshopt: !!src.meshopt}))
  const asSrc = buf => Object.assign(buf, {meshopt: true});

  const hexItem = item => {
    if (typeof item === 'number' && Number.isInteger(item) && item >= -0x80000000 && item <= 0xffffffff) return (item >>> 0).toString(16).padStart(8, '0');
    const s = String(item == null ? '' : item).trim().toLowerCase().replace(/^0x/, '');
    return /^[0-9a-f]{1,8}$/.test(s) ? s.padStart(8, '0') : '';
  };
  const REDUCED = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const lowEnd = () => typeof matchMedia === 'function' && matchMedia('(max-width: 720px), (pointer: coarse)').matches;

  // ---- the pose (2026-12-10, phase 2). The files' bodies stand in the game's rest pose, arms out. relaxArms turns each
  // upper arm down beside the body and bends the elbow a little, by code, on the skeleton's own bones: on the stage the
  // clothes are bound to the same bones (viewer3d bindToBase), so they follow, and their own copies of body bones follow
  // through viewer3d's setPose (poseGrafted). Returns {pose: {bones: {name: {r}}}, armTurn: {L, R}} or null.
  // REST_ARM: the rest pose's upper arm (left; measured on both bodies), for a piece that lacks the forearm
  const REST_ARM = [0.75, -0.65, 0.1];
  function relaxArms(THREE, bones, rootObj, P) {
    if (!P) return null;
    rootObj.updateMatrixWorld(true);
    const wp = b => b.getWorldPosition(new THREE.Vector3()), wq = b => b.getWorldQuaternion(new THREE.Quaternion());
    const out = {}, armTurn = {};
    // turn bone b in world space by qd, keeping its parent: local' = parent^-1 * qd * world
    const turn = (b, qd) => {
      const pw = b.parent ? wq(b.parent) : new THREE.Quaternion();
      b.quaternion.copy(pw.invert().multiply(qd.clone().multiply(wq(b))));
      b.updateMatrixWorld(true);
      out[b.name] = {r: b.quaternion.toArray()};
    };
    for (const side of ['L', 'R']) {
      const U = bones.get(`SKEL_${side}_UpperArm`), F = bones.get(`SKEL_${side}_Forearm`), H = bones.get(`SKEL_${side}_Hand`);
      if (!U) continue;
      const sx = side === 'L' ? 1 : -1;
      const d1 = F ? wp(F).sub(wp(U)).normalize() : new THREE.Vector3(sx * REST_ARM[0], REST_ARM[1], REST_ARM[2]).normalize();
      const t1 = new THREE.Vector3(sx * P.arm[0], P.arm[1], P.arm[2]).normalize();
      const qa = new THREE.Quaternion().setFromUnitVectors(d1, t1);
      armTurn[side] = qa;
      turn(U, qa);
      if (F && H) {
        const d2 = wp(H).sub(wp(F)).normalize(), t2 = d2.clone().add(new THREE.Vector3(-sx * P.fore[0], 0, P.fore[1])).normalize();
        turn(F, new THREE.Quaternion().setFromUnitVectors(d2, t2));
      }
    }
    return Object.keys(out).length ? {pose: {bones: out}, armTurn} : null;
  }
  // the shoulder's helper bones (deltoid, armpit, trapezius...): in the game, rules that are not in the files move them
  // with the arm. Here they take a share of the arm's turn, on the body and on every piece's own copies, so cloth and
  // skin at the shoulder move together instead of poking through each other (seen: a T-shirt through a biker jacket
  // and skin through a sweatshirt at the shoulder without this). armTurn null: back to rest.
  const HELP = /(Delt|Armpit|ArmPit|Trapezius|Scapula|Teres|Collarbone|BM_[LR]_Clavicle)/;
  function moveHelpers(THREE, root, armTurn, share = 0.5) {
    const list = [];
    root.traverse(o => { if (o.isBone && HELP.test(o.name)) list.push(o); });
    for (const b of list) {                     // back to their rest first (a new piece, another pose)
      b.userData.s3dRest ||= b.quaternion.clone();
      b.quaternion.copy(b.userData.s3dRest);
    }
    root.updateMatrixWorld(true);
    if (!armTurn) return;
    for (const b of list) {
      const side = /_L_/.test(b.name) ? 'L' : /_R_/.test(b.name) ? 'R' : '';
      const qa = side && armTurn[side];
      if (!qa || !b.parent) continue;
      const qd = new THREE.Quaternion().slerp(qa, share);
      const pw = b.parent.getWorldQuaternion(new THREE.Quaternion()), bw = b.getWorldQuaternion(new THREE.Quaternion());
      b.quaternion.copy(pw.invert().multiply(qd.multiply(bw)));
      b.updateMatrixWorld(true);
    }
  }

  // ---- pictures from the models (phase 2): one piece alone on a see-through background, the same light and angle for
  // every piece, posed like the stage. One at a time (a queue), each after an idle moment, so the stage never waits;
  // kept in memory as blob: URLs (never written to disk); only while the 3D switch is on.
  // Polite to savegarage.dev (a free host; review of 2026-12-10): at most THUMB_WAIT pictures wait (the newest win, the
  // oldest waiting are dropped), one starts at most every THUMB_GAP ms, a picture whose card left the page or the view
  // (opts.alive() false) is skipped just before it starts, thumbCancel() empties the queue, a picture made once is kept.
  const THUMB_WAIT = 8, THUMB_GAP = 1000;
  const thumbs = new Map(), waiting = [];
  let thumbV = null, thumbHost = null, pumping = false, lastThumb = -Infinity;
  // 2026-12-11 review: thumbClose() counts up thumbGen and stops the model download on its way (thumbCtl): a picture
  // being drawn then stops after its next step, so no new hidden viewer is made after the close
  let thumbGen = 0, thumbCtl = null;
  const hooks = {draw: (...a) => drawThumb(...a), now: () => Date.now(), sleep: ms => new Promise(r => setTimeout(r, ms))};   // tests replace these
  const idle = () => new Promise(r => (typeof requestIdleCallback === 'function' ? requestIdleCallback(() => r(), {timeout: 1200}) : setTimeout(r, 50)));
  function thumb(who, piece, size = 256, opts = {}) {
    if (!enabled()) return Promise.reject(failure('off'));
    if (!WHO.includes(who)) return Promise.reject(new TypeError("who must be 'lucia' or 'jason'"));
    const id = hexItem(piece && typeof piece === 'object' ? piece.item : piece);
    if (!id) return Promise.reject(failure('none'));
    size = Math.max(64, Math.min(512, Math.round(Number(size) || 256)));
    const key = `${who}:${id}:${size}`;
    if (thumbs.has(key)) return thumbs.get(key);
    let job;
    // 2026-12-11 repair: the job keeps the close count from when it was asked (gen): a close while it waits its turn stops it too
    const p = new Promise((resolve, reject) => { job = {who, id, size, gen: thumbGen, resolve, reject, alive: typeof opts.alive === 'function' ? opts.alive : () => true}; });
    thumbs.set(key, p);
    p.catch(() => { if (thumbs.get(key) === p) thumbs.delete(key); });
    waiting.push(job);
    while (waiting.length > THUMB_WAIT) waiting.shift().reject(failure('dropped'));
    void pump();
    return p;
  }
  async function pump() {
    if (pumping) return;
    pumping = true;
    try {
      while (waiting.length) {
        const job = waiting.pop();               // the newest first
        const ok = () => { try { return job.gen === thumbGen && enabled() && job.alive() !== false; } catch { return false; } };
        if (!ok()) { job.reject(failure('gone')); continue; }
        const wait = lastThumb + THUMB_GAP - hooks.now();
        if (wait > 0) {
          await hooks.sleep(wait);
          if (!ok()) { job.reject(failure('gone')); continue; }
        }
        lastThumb = hooks.now();
        try { job.resolve(await hooks.draw(job.who, job.id, job.size, job.gen)); } catch (e) { job.reject(e); }
      }
    } finally { pumping = false; }
  }
  function thumbCancel() { while (waiting.length) waiting.shift().reject(failure('dropped')); }
  // the studio closed: the queue goes and the hidden picture viewer frees its WebGL context
  function thumbClose() {
    thumbCancel();
    thumbGen++;
    try { if (thumbCtl) thumbCtl.abort(); } catch { /* done */ }
    thumbCtl = null;
    try { if (thumbV) thumbV.dispose(); } catch { /* gone */ }
    try { if (thumbHost) thumbHost.remove(); } catch { /* gone */ }
    thumbV = null; thumbHost = null;
  }
  async function drawThumb(who, id, size, gen = thumbGen) {
    if (!enabled()) throw failure('off');
    // 2026-12-11 review: after every wait: the studio closed (thumbClose) or 3D was turned off, so this picture stops
    // (gen: the close count when the picture was asked; 2026-12-11 repair)
    if (gen !== thumbGen) throw failure('gone');
    const signal = (thumbCtl ||= new AbortController()).signal, gone = () => gen !== thumbGen || !enabled();
    const goOn = () => { if (gone()) throw failure('gone'); };
    const idx = await charIndex(who), g = idx.items[id];
    goOn();
    if (!g) throw failure('none');
    let buf;
    try { buf = await bytesOf(g.src.web.file, {bytes: 0}, signal); } catch (e) { throw e && e.name === 'AbortError' ? failure('gone') : e; }
    goOn();
    await idle();
    goOn();
    const {THREE, V} = await modules();
    goOn();
    if (!thumbV || !thumbV.renderer) {
      const host = thumbHost = document.createElement('div');
      host.setAttribute('aria-hidden', 'true');
      Object.assign(host.style, {position: 'fixed', left: '-10000px', top: '0', width: '512px', height: '512px', pointerEvents: 'none'});
      document.body.append(host);
      thumbV = new V.Viewer(host, {view: [0.42, 0.14, 1], quality: 'web', floor: false, backdrop: null, lights: 'studio'});
      thumbV.ro.disconnect();
      thumbV.renderer.setPixelRatio(1);
      thumbV.renderer.toneMappingExposure = 1.08;
      thumbV.scene.environmentIntensity = 0.85;
      thumbV.key.intensity = 2.0; thumbV.rim.intensity = 1.6;
    }
    const v = thumbV;
    v.renderer.setSize(size, size, false);
    v.camera.aspect = 1; v.camera.updateProjectionMatrix();
    const obj = await v.show(asSrc(buf));
    if (gone()) { try { v.clear(); } catch { /* gone */ } throw failure('gone'); }   // the piece goes too (a closed viewer kept it)
    const bones = new Map();
    obj.traverse(o => { if (o.isBone && !bones.has(o.name)) bones.set(o.name, o); });
    const r = relaxArms(THREE, bones, obj, POSES.relaxed);
    moveHelpers(THREE, obj, r ? r.armTurn : null, POSES.relaxed.share);
    obj.traverse(o => { if (o.isSkinnedMesh) o.skeleton.update(); });
    obj.updateMatrixWorld(true);
    // framed on the piece as posed; a pair of gloves: on the right glove alone (both would be two specks)
    const box = new THREE.Box3(), p = new THREE.Vector3();
    const all = new THREE.Box3().setFromObject(obj, true), cx = all.getCenter(new THREE.Vector3()).x;
    obj.traverse(o => {
      if (!o.isMesh || !o.visible) return;
      const n = o.geometry.getAttribute('position')?.count || 0;
      for (let i = 0; i < n; i++) {
        o.getVertexPosition(i, p); p.applyMatrix4(o.matrixWorld);
        if (g.slot !== 'gloves' || p.x < cx) box.expandByPoint(p);
      }
    });
    if (!box.isEmpty()) {
      const c = box.getCenter(new THREE.Vector3()), r = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 0.02);
      const dist = r / Math.sin(THREE.MathUtils.degToRad(v.camera.fov) / 2) * 1.02;
      v.camera.near = dist / 100; v.camera.far = dist * 10; v.camera.updateProjectionMatrix();
      v.controls.target.copy(c);
      v.camera.position.copy(c).addScaledVector(v.view, dist);
      v.controls.update();
    } else v.frame();
    v.render();
    const blob = await new Promise(res => v.renderer.domElement.toBlob(res, 'image/webp', 0.9));   // the frame as drawn now
    v.clear();
    goOn();                                     // closed while the picture was made: no blob: URL is handed out
    if (!blob) throw failure('bad');
    return URL.createObjectURL(blob);
  }

  class Stage {
    constructor(el, {lang, tier, credit = false, pose = 'relaxed'} = {}) {
      style();
      this.el = el;
      this.W = words(lang);
      this.tier = tier === 'hd' || tier === 'face' ? tier : 'web';
      this.pose = POSES[pose] ? pose : 'rest';
      this.seq = 0;
      this.ctl = new AbortController();
      this.who = '';
      this.bodyFor = 0; this.basing = null;     // 2026-12-11 review: the call whose body is loading; the loadBase running
      this.root = document.createElement('div');
      this.root.className = 's3d';
      this.root.tabIndex = 0;
      this.root.setAttribute('role', 'group');
      this.root.innerHTML = '<div class="s3d-canvas"></div><div class="s3d-veil"><div><div class="s3d-ring"></div><p></p></div></div>'
        + '<div class="s3d-bar"><i></i></div><div class="s3d-hint"></div><div class="s3d-note"></div><div class="s3d-credit"></div>'
        + '<div class="s3d-views" role="toolbar"></div>';
      this.$ = sel => this.root.querySelector(sel);
      this.$('.s3d-veil p').textContent = this.W.loading;
      this.$('.s3d-hint').textContent = this.W.hint;
      this.$('.s3d-credit').textContent = credit ? this.W.credit : '';
      this.root.setAttribute('aria-label', this.W.credit);
      for (const v of ['full', 'head', 'hands', 'feet', 'back']) {
        const b = document.createElement('button');
        b.type = 'button'; b.dataset.view = v; b.textContent = this.W[v]; b.setAttribute('aria-pressed', String(v === 'full'));
        b.addEventListener('click', () => this.view(v));
        this.$('.s3d-views').append(b);
      }
      this.root.addEventListener('keydown', e => this.key(e));
      el.classList.remove('s3d-is-failed');
      el.append(this.root);
      this.failed = '';
      if (!enabled()) { this.fail('off'); return; }
      this.ready = this.start();
    }
    emit(type, detail) { try { this.el.dispatchEvent(new CustomEvent(type, {detail, bubbles: true})); } catch { /* gone */ } }
    fail(reason) {
      if (this.failed) return;
      this.failed = reason;
      this.el.classList.add('s3d-is-failed');
      queueMicrotask(() => this.emit('stage3d-failed', {reason}));
    }
    async start() {
      try {
        const {THREE, V} = await modules();
        if (this.disposed) return false;
        this.THREE = THREE; this.V = V;
        this.v = new V.Viewer(this.$('.s3d-canvas'), {view: [0.32, 0.06, 1], quality: lowEnd() ? 'web' : 'hd',
          lights: 'studio', floor: true, backdrop: null});
        this.dress();
        // the stage resized (a narrow column, then a wide one): framed again, so the body never ends up tiny or cut off
        let size = '';
        this.ro = new ResizeObserver(() => {
          const now = `${this.root.clientWidth}x${this.root.clientHeight}`;
          if (now === size) return;
          size = now;
          clearTimeout(this.reframe);
          this.reframe = setTimeout(() => { if (this.v && this.v.base && !this.disposed) { this.tween = null; this.frameBody(); this.pressed('full'); } }, 120);
        });
        this.ro.observe(this.root);
        return true;
      } catch (e) {
        this.fail(e && e.code === 'webgl' ? 'webgl' : 'module');
        return false;
      }
    }
    // the studio: a warmer key, a cool rim, softer shadow, a floor glow and a contact shadow, damped turning
    dress() {
      const {THREE} = this, v = this.v;
      v.renderer.toneMappingExposure = 1.06;
      v.key.color.set(0xfff0e2); v.key.intensity = 2.4;
      v.fill.color.set(0xe2e6ff); v.fill.intensity = 0.55;
      v.rim.color.set(0xb8c8ff); v.rim.intensity = 1.9; v.rim.position.set(-2.2, 3.2, -3.6);
      v.scene.environmentIntensity = 0.62;
      if (v.ground) v.ground.material.opacity = 0.42;
      v.key.shadow.radius = 6;
      const radial = stops => {
        const c = document.createElement('canvas'); c.width = c.height = 256;
        const g = c.getContext('2d'), r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
        for (const [at, col] of stops) r.addColorStop(at, col);
        g.fillStyle = r; g.fillRect(0, 0, 256, 256);
        const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
      };
      const disc = (tex, op) => new THREE.Mesh(new THREE.PlaneGeometry(1, 1),
        new THREE.MeshBasicMaterial({map: tex, transparent: true, depthWrite: false, opacity: op, toneMapped: false}));
      this.glow = disc(radial([[0, 'rgba(255,170,140,0.30)'], [0.45, 'rgba(160,110,200,0.12)'], [1, 'rgba(0,0,0,0)']]), 1);
      this.contact = disc(radial([[0, 'rgba(0,0,0,0.75)'], [0.5, 'rgba(0,0,0,0.32)'], [1, 'rgba(0,0,0,0)']]), 0.55);
      for (const m of [this.glow, this.contact]) { m.rotation.x = -Math.PI / 2; m.visible = false; m.renderOrder = -1; v.scene.add(m); }
      const c = v.controls;
      c.enableDamping = true; c.dampingFactor = 0.085; c.rotateSpeed = 0.75; c.zoomSpeed = 0.9;
      c.maxPolarAngle = Math.PI / 2 + 0.08;                 // never under the floor
      c.addEventListener('start', () => { this.loop(); this.$('.s3d-hint').classList.add('is-gone'); this.pressed(''); });
      this.root.addEventListener('wheel', () => this.loop(), {passive: true});
    }
    // the floor pieces under the body, after the viewer framed it
    floor() {
      const v = this.v, g = v.ground;
      if (!g || !g.visible) return;
      const s = g.scale.x;
      this.glow.position.set(g.position.x, g.position.y + 0.001, g.position.z); this.glow.scale.setScalar(s * 1.9);
      this.contact.position.set(g.position.x, g.position.y + 0.002, g.position.z); this.contact.scale.setScalar(s * 0.62);
      this.glow.visible = this.contact.visible = true;
    }
    // drawing while the camera moves (damping, a camera move), then idle again: nothing runs when nothing changes
    loop() {
      if (this.raf || !this.v || this.disposed) return;
      let still = 0;
      const step = () => {
        this.raf = 0;
        if (!this.v || this.disposed) return;
        if (this.tween) this.tween();
        const moved = this.v.controls.update();
        if (!moved && (this.tween || this.fades)) this.v.render();
        still = moved || this.tween || this.fades ? 0 : still + 1;
        if (still < 12) this.raf = requestAnimationFrame(step);
        else this.v.render();
      };
      this.raf = requestAnimationFrame(step);
    }
    key(e) {
      if (!this.v || !this.shown) return;
      const k = e.key;
      if (k === 'ArrowLeft' || k === 'ArrowRight') this.v.rotate(k === 'ArrowLeft' ? -0.18 : 0.18);
      else if (k === 'ArrowUp' || k === 'ArrowDown') this.v.rotate(0, k === 'ArrowUp' ? 0.12 : -0.12);
      else if (k === '+' || k === '=') this.v.zoom(0.88);
      else if (k === '-' || k === '_') this.v.zoom(1.14);
      else if (/^[1-5]$/.test(k)) this.view(['full', 'head', 'hands', 'feet', 'back'][Number(k) - 1]);
      else return;
      e.preventDefault();
    }
    pressed(name) { for (const b of this.root.querySelectorAll('.s3d-views button')) b.setAttribute('aria-pressed', String(b.dataset.view === name)); }
    // ---- the pose (2026-12-10, phase 2). The files' bodies stand in the game's rest pose, arms out. 'relaxed' turns
    // each upper arm down beside the body and bends the elbow a little, by code, on the body's own bones: the clothes
    // are bound to the same bones (viewer3d bindToBase), so they follow; their own copies of body bones follow through
    // viewer3d's setPose (poseGrafted). 'rest' is the files' own pose. Returns {bones: {name: {r}}} for setPose.
    relaxedPose(bones, rootObj) {
      const r = relaxArms(this.THREE, bones, rootObj, POSES[this.pose]);
      this.armTurn = r ? r.armTurn : null;
      return r ? r.pose : null;
    }
    applyPose(draw = true) {
      const v = this.v;
      if (!v || !v.base) return;
      v.setPose(null, false);                   // the rest pose first: the relaxed one is worked out from it
      const pose = this.pose === 'rest' ? null : this.relaxedPose(v.base.bones, v.base.root);
      v.setPose(pose, false);
      this.helpers();
      if (draw) { v.cull(false); this.frameBody(); }
    }
    helpers() {
      if (this.v && this.v.base) moveHelpers(this.THREE, this.v.base.root, this.pose === 'rest' ? null : this.armTurn, (POSES[this.pose] || {}).share);
    }
    setPose(name) {
      this.pose = POSES[name] ? name : 'rest';
      if (this.v && this.v.base) { this.applyPose(); this.pressed('full'); }
    }
    // the body's box as drawn (skinned: the bones' pose applied)
    bodyBox() {
      const {THREE} = this, v = this.v, root = v.base.root;
      root.updateMatrixWorld(true);
      root.traverse(o => { if (o.isSkinnedMesh && o.visible) o.skeleton.update(); });
      return new THREE.Box3().setFromObject(root, true);
    }
    // full body: room above the head and more at the feet (the view buttons sit there), the same at any width
    frameBody() {
      const {THREE} = this, v = this.v;
      if (!v || !v.base) return;
      v.frame();                                // the floor, the shadow camera, near and far
      const box = this.bodyBox();
      if (box.isEmpty()) return;
      const size = box.getSize(new THREE.Vector3()), centre = box.getCenter(new THREE.Vector3());
      const t = Math.tan(THREE.MathUtils.degToRad(v.camera.fov) / 2), a = v.camera.aspect;
      // the view buttons take the bottom of the stage: the body is fitted, with 5% room each end, in what is left
      const frac = Math.min(0.3, 64 / Math.max(160, this.root.clientHeight || 0));
      const dist = Math.max(size.y * 0.55 / (t * (1 - frac)), size.x * 0.62 / (t * a)) + size.z / 2;
      const target = centre.clone();
      target.y -= frac * dist * t;              // the body centred in the part above the buttons
      v.camera.near = Math.max(dist / 200, 0.005); v.camera.far = dist * 20; v.camera.updateProjectionMatrix();
      v.controls.minDistance = dist * 0.1; v.controls.maxDistance = dist * 3;
      v.controls.target.copy(target);
      v.camera.position.copy(target).addScaledVector(v.view, dist);
      v.controls.update();
      v.home = {target: target.clone(), position: v.camera.position.clone()};
      this.floor();
      v.render();
    }
    // where a view looks from: {target, position}; the close views fit a span (metres) at any width
    viewPose(name) {
      const {THREE} = this, v = this.v, B = v.base.bones, box = this.bodyBox();
      const at = n => { const b = B.get(n); return b ? b.getWorldPosition(new THREE.Vector3()) : null; };
      const t = Math.tan(THREE.MathUtils.degToRad(v.camera.fov) / 2), fit = span => span / 2 / (t * Math.min(1, v.camera.aspect)) / (1 - Math.min(0.3, 64 / Math.max(160, this.root.clientHeight || 0)));
      // the part of the stage above the view buttons: a close view is centred there too
      const frac = Math.min(0.3, 64 / Math.max(160, this.root.clientHeight || 0));
      const put = (target, dir, dist) => {
        const d = new THREE.Vector3(...dir).normalize(), tg = target.clone();
        tg.y -= frac * dist * t;
        return {target: tg, position: tg.clone().addScaledVector(d, dist)};
      };
      if (name === 'full') return {target: v.home.target.clone(), position: v.home.position.clone()};
      if (name === 'back') { const d = v.home.position.distanceTo(v.home.target); return put(v.home.target.clone(), [-0.25, 0.06, -1], d); }
      if (name === 'head') {
        const h = at('SKEL_Head');
        if (!h) return null;
        const top = Math.max(box.max.y, h.y + 0.12);
        return put(new THREE.Vector3(h.x, (h.y + top) / 2 - 0.02, h.z + 0.02), [0.18, 0.04, 1], fit(0.46));
      }
      if (name === 'hands') {
        const l = at('SKEL_L_Hand'), r = at('SKEL_R_Hand');
        if (!l || !r) return null;
        if (v.camera.aspect < 0.9) { r.y -= 0.04; return put(r, [-0.45, 0.12, 1], fit(0.42)); }   // narrow: the right hand, closer
        const mid = l.clone().add(r).multiplyScalar(0.5);
        mid.y -= 0.04;
        return put(mid, [0.1, 0.12, 1], fit(Math.abs(l.x - r.x) + 0.34));
      }
      if (name === 'feet') {
        const l = at('SKEL_L_Foot'), r = at('SKEL_R_Foot');
        if (!l || !r) return null;
        const mid = l.clone().add(r).multiplyScalar(0.5);
        mid.y = box.min.y + 0.09; mid.z += 0.05;
        return put(mid, [0.3, 0.42, 1], fit(Math.max(0.62, Math.abs(l.x - r.x) + 0.36)));
      }
      return null;
    }
    // a smooth camera move to a view of the body
    view(name) {
      const v = this.v;
      if (!v || !v.base || !v.home) return;
      const to = this.viewPose(name);
      if (!to) return;
      const c = v.controls, p0 = v.camera.position.clone(), t0 = c.target.clone(), p1 = to.position, t1 = to.target;
      this.pressed(name);
      if (REDUCED()) { c.target.copy(t1); v.camera.position.copy(p1); c.update(); v.render(); return; }
      const {THREE} = this, s0 = new THREE.Spherical().setFromVector3(p0.clone().sub(t0)), s1 = new THREE.Spherical().setFromVector3(p1.clone().sub(t1));
      let dt = s1.theta - s0.theta;
      dt = Math.atan2(Math.sin(dt), Math.cos(dt));                            // the short way round
      const start = performance.now(), ms = 720, s = new THREE.Spherical(), off = new THREE.Vector3();
      this.tween = () => {
        const k = Math.min(1, (performance.now() - start) / ms), e = ease(k);
        c.target.lerpVectors(t0, t1, e);
        s.set(s0.radius + (s1.radius - s0.radius) * e, s0.phi + (s1.phi - s0.phi) * e, s0.theta + dt * e);
        v.camera.position.copy(c.target).add(off.setFromSpherical(s));
        if (k >= 1) { this.tween = null; c.update(); v.render(); }
      };
      this.loop();
    }
    // fade pieces in or out (each mesh's own materials; put back as they were at the end)
    fade(objs, from, to, ms) {
      const seen = new Set(), mats = [];
      for (const o of objs) o && o.traverse(m => { if (m.isMesh || m.isLineSegments2) for (const x of [].concat(m.material || [])) seen.add(x); });
      for (const x of seen) { mats.push([x, x.transparent, x.opacity]); x.transparent = true; x.opacity *= from; x.needsUpdate = true; }
      if (!mats.length || REDUCED()) { for (const [x, tr, op] of mats) { x.transparent = tr; x.opacity = to ? op : 0; x.needsUpdate = true; } return Promise.resolve(); }
      this.fades = (this.fades || 0) + 1;
      return new Promise(done => {
        const start = performance.now();
        const step = () => {
          const k = Math.min(1, (performance.now() - start) / ms), e = from + (to - from) * ease(k);
          for (const [x, , op] of mats) x.opacity = op * e;
          if (k < 1 && !this.disposed) { requestAnimationFrame(step); return; }
          for (const [x, tr, op] of mats) { x.transparent = tr; x.opacity = op; x.needsUpdate = true; }
          this.fades--;
          done();
        };
        requestAnimationFrame(step);
        this.loop();
      });
    }
    busy(done, total) {
      this.root.classList.toggle('is-busy', done < total);
      this.$('.s3d-bar i').style.width = total ? `${Math.round(done / total * 100)}%` : '0';
      this.$('.s3d-veil p').textContent = total > 1 ? fill(this.W.loadingN, {n: done, m: total}) : this.W.loading;
    }

    async setLook(who, pieces) {
      const seq = ++this.seq, t0 = performance.now(), stats = {bytes: 0};
      const out = {ok: false, who, shown: [], missing: [], similar: [], seconds: 0, bytes: 0};
      if (this.failed) return Object.assign(out, {reason: this.failed});
      if (!WHO.includes(who)) throw new TypeError("who must be 'lucia' or 'jason'");
      const list = (Array.isArray(pieces) ? pieces : []).slice(0, 40).map(p => ({item: p && p.item, code: p && p.code, slot: p && p.slot, id: hexItem(p && p.item)}));
      const stale = () => seq !== this.seq || this.disposed;
      const signal = this.ctl.signal;
      // 2026-12-11 review: this look's downloads stop when a newer look comes (its waiting ones leave the queue unsent),
      // so a newer look never waits behind an old one; the character's index, shared, keeps the stage's own signal
      try { if (this.lookCtl) this.lookCtl.abort(); } catch { /* done */ }
      const look = this.lookCtl = new AbortController();
      try {
        if (!(await this.ready) || stale()) return Object.assign(out, {reason: this.failed || 'stale'});
        const v = this.v, idx = await charIndex(who, signal);
        if (stale()) return Object.assign(out, {reason: 'stale'});
        // 'face': the body (face, skin) from the hd files, the clothes from the web ones
        const tierOf = (t, body) => (t ? ((this.tier === 'hd' || (body && this.tier === 'face')) && t.hd) || t.web : null);
        // what to wear: each piece with a model, by item id (the slot key, as in Save Garage); the body's own hair
        // unless strand hair is worn
        const want = new Map();
        for (const p of list) {
          const g = p.id && idx.items[p.id];
          if (!g) { out.missing.push({item: p.item, code: p.code, slot: p.slot, reason: 'none'}); continue; }
          if (!want.has(p.id)) want.set(p.id, {g, p});
        }
        if (idx.hair && ![...want.values()].some(x => x.g.hair && x.g.slot === 'hair')) want.set('base-hair', {g: {src: idx.hair, layer: '', hides: []}});
        // 2026-12-11 review: the body in the viewer is known only after loadBase. While an older call's body is still on
        // its way (bodyFor), this call loads its own body too, so the latest call always wins (Lucia -> Jason -> Lucia)
        const newBody = this.bodyFor !== 0 || this.who !== who;
        if (newBody) this.bodyFor = seq;
        const todo = [...want].filter(([k]) => newBody || !v.slots.has(k));
        const total = todo.length + (newBody ? 1 : 0);
        let done = 0;
        this.emit('stage3d-loading', {who, done, total});
        this.busy(done, total);
        const tick = () => { done++; this.busy(done, total); this.emit('stage3d-loading', {who, done, total}); };
        // the body first when it changes (one parse, the old one stays on show until the new is ready)
        let bodyBuf = null;
        const bodyP = newBody ? bytesOf(tierOf(idx.base, true).file, stats, look.signal, true) : null;
        if (bodyP) bodyP.catch(() => {});                  // awaited below, after the pieces
        const got = await Promise.all(todo.map(async ([k, x]) => {
          try {
            const buf = await bytesOf(tierOf(x.g.src).file, stats, look.signal);
            if (stale()) return null;
            const obj = await v.parse(buf, {meshopt: true});
            tick();
            return [k, x, obj];
          } catch (e) {
            if (e && e.name === 'AbortError') throw e;
            tick();
            if (x.p) out.missing.push({item: x.p.item, code: x.p.code, slot: x.p.slot, reason: e && e.code === 'offline' ? 'offline' : 'bad'});
            return null;
          }
        }));
        if (newBody) { bodyBuf = await bodyP; }
        if (stale() || !this.v) return Object.assign(out, {reason: 'stale'});
        const first = !this.shown;
        if (newBody) {
          if (!first) { const old = [v.base.root, ...[...v.slots.values()].map(s => s.root)].filter(Boolean); await this.fade(old, 1, 0, 180); }
          if (stale()) return Object.assign(out, {reason: 'stale'});
          // one body load at a time: an older one still running ends first, so the newest body is the one left on show
          if (this.basing) { await this.basing.catch(() => {}); if (stale()) return Object.assign(out, {reason: 'stale'}); }
          const load = this.basing = v.loadBase(asSrc(bodyBuf), {meshLayers: idx.layers || {}});
          try { await load; } finally { if (this.basing === load) this.basing = null; }
          // a newer call came meanwhile: the viewer holds a body no current call asked for, so the next call loads its own
          if (stale()) { this.who = ''; return Object.assign(out, {reason: 'stale'}); }
          this.applyPose(false);
          tick();
          this.who = who;
          if (this.bodyFor === seq) this.bodyFor = 0;
        }
        // swap: the new pieces in at nothing, the old ones out, then one cull
        const leaving = [...v.slots.keys()].filter(k => !want.has(k));
        const coming = [];
        for (const x of got) if (x) { v.putSlot(x[0], x[2], {layer: x[1].g.layer, hides: x[1].g.hides, tint: x[1].g.tint, defer: true}); coming.push(x[2]); }
        if (coming.length) this.helpers();
        v.cull(false);
        if (newBody) { this.frameBody(); this.pressed('full'); }
        if (!first && !newBody && (coming.length || leaving.length)) {
          await Promise.all([this.fade(coming, 0, 1, 260), this.fade(leaving.map(k => v.slots.get(k).root), 1, 0, 200)]);
        } else if (newBody && !first) await this.fade([v.base.root, ...coming], 0, 1, 320);
        if (stale()) return Object.assign(out, {reason: 'stale'});
        for (const k of leaving) v.removeSlot(k, false);
        v.cull(false);
        v.render();
        if (!this.shown) { this.shown = true; this.root.classList.add('is-shown'); setTimeout(() => this.$('.s3d-hint').classList.add('is-gone'), 4500); }
        this.busy(total, total);
        this.$('.s3d-veil p').textContent = '';   // the model shows: no left-over "Loading … 5 of 5" for screen readers
        for (const [k, x] of want) if (x.p && v.slots.has(k)) { out.shown.push(x.p.item); if (x.g.similar) out.similar.push(x.p.item); }
        for (const m of out.missing) this.emit('stage3d-miss', m);
        const missing = out.missing.length;
        this.$('.s3d-note').textContent = missing ? fill(this.W.missing, {n: missing}) : '';
        Object.assign(out, {ok: true, seconds: Math.round(performance.now() - t0) / 1000, bytes: stats.bytes});
        this.emit('stage3d-ready', out);
        return out;
      } catch (e) {
        if (e && e.name === 'AbortError') return Object.assign(out, {reason: 'stale'});
        if (stale()) return Object.assign(out, {reason: 'stale'});
        // the body or the list could not be had: the page's flat stage
        this.fail(e && ['offline', 'blocked', 'bad', 'none', 'webgl', 'module'].includes(e.code) ? (e.code === 'none' ? 'offline' : e.code) : 'bad');
        return Object.assign(out, {reason: this.failed});
      } finally {
        if (this.bodyFor === seq) this.bodyFor = 0;
      }
    }
    dispose() {
      this.disposed = true;
      this.seq++;
      try { this.ctl.abort(); if (this.lookCtl) this.lookCtl.abort(); } catch { /* done */ }
      cancelAnimationFrame(this.raf);
      clearTimeout(this.reframe);
      this.ro?.disconnect();
      try { for (const m of [this.glow, this.contact]) if (m) { m.geometry.dispose(); m.material.map?.dispose(); m.material.dispose(); } } catch { /* gone */ }
      try { this.v && this.v.dispose(); } catch { /* gone */ }
      this.v = null;
      this.root.remove();
      this.el.classList.remove('s3d-is-failed');
    }
  }

  // a lost WebGL context (graphics memory ran out): viewer3d tells its host ('sg-3d-lost'); the stage gives up and the
  // page's flat stage shows
  document.addEventListener('sg-3d-lost', e => {
    const st = e.target && e.target.closest && e.target.closest('.s3d');
    if (st && st.__stage) st.__stage.fail('webgl');
  });

  window.Stage3D = {
    enabled, setEnabled, switchEl,
    mount(el, opts) {
      if (!el || !el.append) throw new TypeError('mount needs an element');
      const s = new Stage(el, opts);
      s.root.__stage = s;
      return s;
    },
    // the page's way in (ui/outfit-studio.js): create() now, mount(el) when its element exists; on(name, fn) for
    // 'failed', 'ready', 'loading' and 'miss' (fn gets the event's detail). Nothing loads while the switch is off.
    create(opts = {}) {
      let st = null;
      const subs = {};
      const relay = name => e => { for (const fn of subs[name] || []) { try { fn(e.detail || {}); } catch { /* the page's own */ } } };
      return {
        on(name, fn) { (subs[name] ||= []).push(fn); return this; },
        mount(el) {
          if (st) return this;
          for (const n of ['failed', 'ready', 'loading', 'miss']) el.addEventListener('stage3d-' + n, relay(n));
          st = window.Stage3D.mount(el, opts);
          return this;
        },
        setLook(who, pieces) { return st ? st.setLook(who, pieces) : Promise.resolve({ok: false, reason: 'off'}); },
        view(name) { if (st) st.view(name); },
        setPose(name) { if (st) st.setPose(name); },
        dispose() { if (st) st.dispose(); st = null; },
        get stage() { return st; },
      };
    },
    words, choice,
    // a picture thumb() made, as markup for a page that draws with strings (the URL is a blob: of this page)
    thumbImg(url, cls = '') { return /^blob:/.test(String(url)) ? `<img class="s3d-thumb ${String(cls).replace(/[^\w -]/g, '')}" src="${url}" alt="" draggable="false">` : ''; },
    hexItem, thumb, thumbCancel, thumbClose,
    // 2026-12-11 review: true when the loaded index shows this piece with a stand-in model (Save Garage: 'the nearest
    // model of its type'), false for its own model, undefined while the index is not loaded or for a piece without a
    // model. Answers at once and never asks the server (the studio marks its cards with it).
    isSimilar(who, piece) {
      const j = indexLoaded.get(who), id = hexItem(piece && typeof piece === 'object' ? piece.item : piece);
      const g = j && id && Object.prototype.hasOwnProperty.call(j.items, id) ? j.items[id] : null;
      return g ? g.similar === true : undefined;
    },
    _thumbHooks: hooks, _thumbWaiting: () => waiting.length,   // the page test's view of the picture queue
    _net: NET,                                // the page test's view of the download limits
    POSES,                                    // the pose numbers (the test page tunes them)
    forget() { indexes.clear(); indexLoaded.clear(); bytesKept.clear(); kept = 0; for (const p of thumbs.values()) p.then(u => URL.revokeObjectURL(u), () => {}); thumbs.clear(); }
  };
})();
