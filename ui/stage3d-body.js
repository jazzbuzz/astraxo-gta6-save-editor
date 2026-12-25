// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// Astra XO by JazzBuzz, GPL-3.0
// The body sliders on the dressed figure of ui/stage3d.js (2026-12-22, the owner: "Whatever we put on in the outfit studio ... it will show in
// the body slider, so they can also adjust their body"). Load as a classic script after ui/stage3d.js; the stage's setBody(who, values) uses
// window.Stage3DBody when it is there. The maths is in ui/stage3d-body-core.js (a module, loaded when a body is first asked for), the slow part
// of it in ui/stage3d-body-worker.js. How each slider moves the skin is the Body Editor's own (ui/body3d/live.js loadBody: one body for both pages).
//
//   set(stage, who, values)  values {slider name as in ui/body3d/moves.js: -1..1} or null (the game's own). Kept per character over every later
//                            setLook. Answers {ok, ms, moved, reason}; a quick drag ends at its last value (each call waits for the one before)
//   again(stage)             after a setLook: the new meshes get the body too (setLook waits for it before the new look shows)
//   active(stage)            true while sliders move the body of the character on show (the stage then leaves its fixed shape out)
//   drop(stage)              the figure is gone
//
// What moves: the body (its own skin, another person's whole body), every garment, jewellery, gloves, shoes; small hard parts as a whole.
// What does not: hair, beards, brows, lashes, eyes, teeth, pieces held by a bone (they follow their bone). Only the rest positions and their
// normals change (ui/stage3d-fit.js body(): the file's own positions stay, for the cover, the tattoos and the hats), so the pose, the heels
// and the skeleton stay on top, and where a loose garment hides the body, body and garment move together.
(function () {
  if (window.Stage3DBody) return;
  const NOT = new Set(['hair', 'beard', 'brows', 'lashes', 'eyes', 'teeth']), HARD = new Set(['watch', 'bracelet']), SKIN = new Set(['head', 'body upper', 'body lower']);
  const FACE = /Eyeball|Iris|Pupil|Teeth|Tongue/i, WAIT = 8000, DM = 10;
  let core = null, worker = null, users = 0, jobs = 0;
  // the layer rule (C.links / C.keep) is OFF: measured on Lucia (5 pieces x 8 bodies) it did not lower the points that change sides (on: 735,
  // off: 299 of about 5,000) and it pulled trousers into the skin under a jacket's hem. Kept here, off, for the next try (2026-12-22)
  const OPT = {layers: false};
  const waiting = new Map(), skins = new Map(), ready = new Set(), told = new Set(), ties = new Map(), states = new WeakMap();
  const ids = new WeakMap(); let nextId = 1;
  const idOf = a => { let i = ids.get(a); if (!i) ids.set(a, i = nextId++); return i; };
  const base = () => (window.Stage3D && window.Stage3D.tools && window.Stage3D.tools.BASE) || new URL('.', document.baseURI).href;
  const coreP = () => core ||= import(base() + 'stage3d-body-core.js');
  const clean = values => { const out = {}; if (values && typeof values === 'object') for (const [k, v] of Object.entries(values)) { const x = Number(v); if (Number.isFinite(x) && Math.abs(x) >= 1e-3) out[k] = Math.max(-1, Math.min(1, x)); } return out; };
  const stateOf = stage => { let s = states.get(stage); if (!s) { states.set(stage, s = {values: {}, busy: null, again: false, on: false, moved: new Set()}); users++; } return s; };

  // ---- the worker (one for every figure of the page), and the skin of each character in it
  function work() {
    if (worker) return worker;
    try {
      worker = new Worker(base() + 'stage3d-body-worker.js', {type: 'module', name: 'stage3d-body'});
      worker.onmessage = ({data: m}) => { const w = waiting.get(m.id); if (!w) return; waiting.delete(m.id); if (m.error) w.fail(new Error(m.error)); else w.done(m.t); };
      worker.onerror = e => { e.preventDefault?.(); const was = worker; worker = null; told.clear(); for (const w of waiting.values()) w.fail(new Error('worker')); waiting.clear(); try { was.terminate(); } catch { /* gone */ } };
    } catch { worker = null; }
    return worker;
  }
  async function skinFor(who) {
    if (!skins.has(who)) {
      const p = (async () => {
        const [{loadBody}, C] = await Promise.all([import(base() + 'body3d/live.js'), coreP()]);
        const S = C.skinOf(await loadBody(who, window.Stage3D.tools)); ready.add(who); return S;
      })();
      skins.set(who, p); p.catch(() => skins.delete(who));
    }
    return skins.get(who);
  }
  // how a group of meshes lies on the skin: in the worker (else here), once per group; kept for the last few
  async function tieFor(who, S, g) {
    const key = who + '|' + g.kind + '|' + g.meshes.map(m => idOf(m.geometry.getAttribute('position'))).join(',');
    if (ties.has(key)) { const t = ties.get(key); ties.delete(key); ties.set(key, t); return t; }
    const p = (async () => {
      const mesh = {P: g.P, N: g.N, tri: g.tri, kind: g.kind}, w = work();
      if (!w) return (await coreP()).tie(S, mesh);
      if (!told.has(who)) { w.postMessage({op: 'skin', who, S}); told.add(who); }
      const id = ++jobs;
      return new Promise((done, fail) => { waiting.set(id, {done, fail}); w.postMessage({op: 'tie', id, who, mesh}); });
    })();
    ties.set(key, p); p.catch(() => ties.delete(key));
    while (ties.size > 40) ties.delete(ties.keys().next().value);
    return p;
  }

  // ---- what is on the stage: the body's meshes as one group, each worn piece as one (its meshes worked on together: no gap between them)
  const home = a => (window.Stage3DFit && window.Stage3DFit.home ? window.Stage3DFit.home(a) : a);
  function faceShare(o) {
    const g = o.geometry, si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight'), bones = o.skeleton && o.skeleton.bones; if (!si || !sw || !bones) return 0;
    let on = 0, all = 0; for (let i = 0; i < si.count; i += 3) for (let k = 0; k < 4; k++) { const w = sw.getComponent(i, k); if (!w) continue; all += w; if (FACE.test((bones[si.getComponent(i, k)] || {}).name || '')) on += w; }
    return all ? on / all : 0;
  }
  function groupsOf(stage) {
    const v = stage.v, THREE = stage.THREE, root = v.base.root, slots = [...v.slots], roots = new Set(slots.map(([, s]) => s.root)), out = [];
    root.updateMatrixWorld(true);
    const Rinv = root.matrixWorld.clone().invert(), mesh = o => o.isSkinnedMesh && !o.userData.s3dStandIn && o.geometry && o.geometry.getAttribute('position') && o.geometry.getAttribute('normal') && (o.userData.sgIndex || o.geometry.index);
    const add = (list, kind, slot) => { if (list.length) out.push({kind, slot, meshes: list}); };
    const own = []; const walk = o => { if (roots.has(o)) return; if (mesh(o) && faceShare(o) < 0.5) own.push(o); for (const c of o.children) walk(c); }; walk(root);
    add(own, 'skin', '');
    for (const [k, s] of slots) {
      const slot = stage.slotOf(k); if (s.hair || k === 'base-hair' || k.startsWith('hair-of:') || NOT.has(slot)) continue;
      const list = []; s.root.traverse(o => { if (mesh(o)) list.push(o); });
      add(list, SKIN.has(slot) ? 'skin' : HARD.has(slot) ? 'rigid' : 'cloth', slot);
    }
    // each group's points and normals at rest in the root's space (decimetres), its triangles over all its meshes
    for (const g of out) {
      let n = 0, nt = 0; const at = [];
      for (const o of g.meshes) { at.push(n); n += o.geometry.getAttribute('position').count; nt += (o.userData.sgIndex || o.geometry.index.array).length; }
      const P = new Float32Array(n * 3), N = new Float32Array(n * 3), tri = new Uint32Array(nt), p = new THREE.Vector3(), mats = [];
      let t = 0;
      g.meshes.forEach((o, j) => {
        const mm = new THREE.Matrix4().multiplyMatrices(Rinv, o.matrixWorld), nm = new THREE.Matrix3().getNormalMatrix(mm), pos = home(o.geometry.getAttribute('position')), nor = home(o.geometry.getAttribute('normal')), a = at[j];
        for (let i = 0; i < pos.count; i++) { p.fromBufferAttribute(pos, i).applyMatrix4(mm).multiplyScalar(DM).toArray(P, (a + i) * 3); p.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize().toArray(N, (a + i) * 3); }
        const ix = o.userData.sgIndex || o.geometry.index.array; for (let q = 0; q < ix.length; q++) tri[t++] = ix[q] + a;
        mats.push({back: new THREE.Matrix3().setFromMatrix4(mm).invert(), nback: new THREE.Matrix3().getNormalMatrix(mm).invert(), same: mm.elements.every((x, i) => Math.abs(x - (i % 5 ? 0 : 1)) < 1e-6)});
      });
      Object.assign(g, {P, N, tri, at, mats});
    }
    return out;
  }

  // ---- the move itself: the skin's sum, carried to each group, written into its meshes (the file's own positions are kept by Stage3DFit.body)
  function put(THREE, g, t, D, C) {
    let most = 0; for (let p = 0; p < D.length; p++) { const a = Math.abs(D[p]); if (a > most) most = a; }
    const moved = most > 1e-4, F = window.Stage3DFit, v = new THREE.Vector3();
    const Nn = moved ? C.normalsTo(t, D, g.N) : null;
    g.meshes.forEach((o, j) => {
      const gm = o.geometry, pos = gm.getAttribute('position'), nor = gm.getAttribute('normal'), a = g.at[j], n = pos.count, {back, nback} = g.mats[j];
      let B = null, N = null;
      if (moved) {
        B = (g.B ||= [])[j] ||= new Float32Array(n * 3); N = (g.Nb ||= [])[j] ||= new Float32Array(n * 3);
        if (g.mats[j].same) { for (let p = 0, q = a * 3; p < n * 3; p++, q++) { B[p] = D[q] / DM; N[p] = Nn[q]; } }    // (the usual case: the mesh's space is the root's)
        else for (let i = 0; i < n; i++) { v.fromArray(D, (a + i) * 3).multiplyScalar(1 / DM).applyMatrix3(back).toArray(B, i * 3); v.fromArray(Nn, (a + i) * 3).applyMatrix3(nback).normalize().toArray(N, i * 3); }
      }
      if (F && F.body) F.body(pos, B, nor, N);
      gm.boundingBox = null; gm.boundingSphere = null; o.boundingSphere = null; o.boundingBox = null;
    });
    return moved;
  }
  async function apply(stage, s) {
    const v = stage.v, who = stage.who;
    if (!v || !v.base || !who || stage.disposed) return {ok: false, reason: 'off', moved: 0};
    const values = s.values[who] || {}, on = Object.keys(values).length > 0, THREE = stage.THREE;
    if (!on && !s.moved.size) return {ok: true, moved: 0};
    const look = stage.seq, base0 = v.base.root, live = () => !stage.disposed && stage.v === v && v.base && v.base.root === base0 && stage.who === who && stage.seq === look;
    const t0 = performance.now(), [C, S] = await Promise.all([coreP(), on ? skinFor(who) : null]), t1 = performance.now();
    if (!live()) { s.again = true; return {ok: false, reason: 'stale', moved: 0}; }
    // the groups, kept while the same meshes are on show (a slider drag only sums again)
    const key = [idOf(base0), ...[...v.slots].map(([k, x]) => k + ':' + idOf(x.root) + (x.hidden ? 'h' : ''))].join('|');
    if (!s.groups || s.groupsKey !== key) { s.groups = groupsOf(stage); s.groupsKey = key; }
    const groups = s.groups;
    const list = on ? await Promise.all(groups.map(g => tieFor(who, S, g).then(t => [g, t]))) : groups.map(g => [g, null]);
    if (!live()) { s.again = true; return {ok: false, reason: 'stale', moved: 0}; }
    const t2 = performance.now(), T = on ? C.total(S, values).T : null; let moved = 0; const now = new Set();
    // each piece's move; then where a piece lies under another one (C.links, worked out once a pair), it is kept under it (C.keep). Twice:
    // a top under a shirt under a jacket
    const Ds = on ? list.map(([g, t]) => C.carryTo(t, T, undefined, 3, S).D) : [];
    if (on && OPT.layers) {
      if (s.linksKey !== key) { s.links = new Map(); s.linksKey = key; }
      const l = (x, y) => { const q = x + ':' + y; if (!s.links.has(q)) s.links.set(q, C.links(list[x][1], list[y][1])); return s.links.get(q); };
      for (let pass = 0; pass < 2; pass++) list.forEach(([a, ta], i) => { if (a.kind === 'skin') return; list.forEach(([b, tb], j) => {
        if (i === j || b.kind === 'skin') return; const k = 'o' + i + ':' + j; if (!s.links.has(k)) s.links.set(k, C.order(l(i, j), l(j, i))); const L = s.links.get(k); if (L) C.keep(ta, Ds[i], L, tb, Ds[j]); }); });
    }
    for (const [x, [g, t]] of list.entries()) {
      if (t) { if (put(THREE, g, t, Ds[x], C)) { moved++; for (const o of g.meshes) now.add(o); } }
      else for (const o of g.meshes) if (s.moved.has(o)) { window.Stage3DFit?.body?.(o.geometry.getAttribute('position'), null, o.geometry.getAttribute('normal'), null); o.boundingSphere = null; }
    }
    if (now.size || s.moved.size) base0.userData.s3dShape = (base0.userData.s3dShape || 0) + 1;       // (2026-12-25 the hair lies on this body: ui/stage3d-hair.js skin, stage3d.js shaped)
    s.moved = now;
    if (s.on !== on) { s.on = on; try { stage.quietly(() => stage.applyPose(false)); } catch { /* the pose as it was */ } }
    stage.draw();
    stage.shaped?.();
    return {ok: true, moved, parts: {body: Math.round(t1 - t0), fit: Math.round(t2 - t1), move: Math.round(performance.now() - t2)}};   // (where the time went: the body, the fit of new meshes, the move)
  }
  // one run at a time per figure; a call while one runs is done right after it, with the values asked last
  function run(stage) {
    const s = stateOf(stage);
    if (s.busy) { s.again = true; return s.busy; }
    s.busy = (async () => { let r; try { do { s.again = false; r = await apply(stage, s); } while (s.again && !stage.disposed); return r; } catch (e) { return {ok: false, reason: String(e && e.message || e), moved: 0}; } finally { s.busy = null; } })();
    return s.busy;
  }

  window.Stage3DBody = Object.freeze({
    async set(stage, who, values) {
      const t0 = performance.now(), s = stateOf(stage);
      if (who !== 'lucia' && who !== 'jason') throw new TypeError("who must be 'lucia' or 'jason'");
      s.values[who] = clean(values);
      const r = who === stage.who ? await run(stage) : {ok: true, moved: 0, reason: 'later'};
      const out = Object.assign({ok: false, moved: 0}, r, {ms: Math.round(performance.now() - t0)});
      try { stage.emit('stage3d-body', {who, ok: out.ok, ms: out.ms}); } catch { /* gone */ }
      return out;
    },
    again(stage) {
      const s = states.get(stage); if (!s || (!s.moved.size && !Object.keys(s.values[stage.who] || {}).length)) return Promise.resolve({ok: true, moved: 0});
      // the body itself is loaded only once (some seconds, the first time): until it is here the new look shows at once and takes the body when it comes
      const r = run(stage); if (!ready.has(stage.who) && Object.keys(s.values[stage.who] || {}).length) return Promise.resolve({ok: true, moved: 0, reason: 'later'});
      return Promise.race([r, new Promise(x => setTimeout(() => x({ok: false, reason: 'late'}), WAIT))]);
    },
    active(stage) { const s = states.get(stage); return !!s && !!stage.who && Object.keys(s.values[stage.who] || {}).length > 0; },
    values(stage, who) { const s = states.get(stage); return s ? Object.assign({}, s.values[who] || {}) : {}; },
    drop(stage) {
      if (!states.has(stage)) return; states.delete(stage);
      if (--users <= 0) { users = 0; try { worker && worker.terminate(); } catch { /* gone */ } worker = null; told.clear(); ties.clear(); for (const w of waiting.values()) w.fail(new Error('gone')); waiting.clear(); }
    },
    _core: coreP, _opt: OPT,
  });
})();
