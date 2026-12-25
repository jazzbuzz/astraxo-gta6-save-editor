'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// The shops' cosmetics on the dressed 3D figure of ui/stage3d.js (2026-12-23, the owner: "their teeth, their eyes, everything he shows. Whatever
// we put on him has to show next to him and on the dummy"). Load as a classic script after ui/stage3d.js; the stage's setLook uses
// window.Stage3DCos when it is there (opts.cos: the rows of engine/cosmetics.py that are worn after the picks, [{id, kind, name, group, colour}]).
//
//   want(list)               the rows checked: {rows, models: the piercings whose own model Save Garage's index may have, key} or null (none)
//   on(stage, want)          after the look's meshes are in place: {shown: [ids], missing: [ids], why: {id: 'none' | 'gloves' | 'body'}, ms}
//                            teeth: the grill over the game's own teeth (the teeth mesh of the head, its UV rows and tooth bones);
//                            nails: the polish over the nail of each finger (the island of the finger's last bone that all ten share);
//                            piercings: the shop's own model when the index has one (setLook draws it like a piece), else small rings,
//                            studs and bars made here, on the face's own bones and skin; make-up and toe nails: not drawn (no layer for it)
//   viewPose(stage, name, put, fit)  the 'teeth' camera (close to the mouth), else null
//   viewed(stage, name)      the camera went to a view: the teeth picture beside the figure shows in 'teeth' (the lips stay closed: the skin
//                            of the face has no jaw, so the mouth can't open without breaking the face; measured on the game's heads)
//   words(lang)              this file's texts (ui/stage3d-cosmetics.locales.js)
// Nothing is loaded and nothing runs per frame: the parts are made once per look (a few ms) and follow their bones like the body.
(function () {
  if (window.Stage3DCos) return;
  const HEX = /^[0-9a-f]{8}$/, KINDS = new Set(['teeth', 'nails', 'toenails', 'makeup', 'piercings', 'beard']), MOST = 24;
  const TOOTH = /Teeth/, TOOTH_V = 0.745, TIP = /^SKEL_[LR]_Finger(02|13|23|33|43)$/, HEAD = /^(BM_Head|SKEL_Head)$/;
  const LAYER = 5;                                     // the teeth picture's own layer of the scene (only the teeth are on it)
  const states = new WeakMap(), cache = new WeakMap();
  const stateOf = st => { let s = states.get(st); if (!s) states.set(st, s = {objs: [], tex: [], teeth: null, pic: '', box: null, rows: [], seen: false}); return s; };

  // ---- the rows: only cosmetics, each once, at most MOST
  function want(list) {
    if (!Array.isArray(list)) return null;
    const rows = [], seen = new Set();
    for (const r of list) {
      if (!r || typeof r !== 'object' || !HEX.test(String(r.id || '').toLowerCase()) || !KINDS.has(r.kind)) continue;
      const id = String(r.id).toLowerCase(); if (seen.has(id)) continue; seen.add(id);
      rows.push({id, kind: r.kind, name: String(r.name || ''), group: String(r.group || ''), colour: /^#[0-9a-f]{6}$/i.test(r.colour || '') ? r.colour : ''});
      if (rows.length >= MOST) break;
    }
    if (!rows.length) return null;
    return {rows, models: rows.filter(r => r.kind === 'piercings').map(r => r.id), key: rows.map(r => r.id).join(',')};
  }

  // ---- the look of each kind, from the game's own name
  const METALS = [[/rose gold/, '#e8a48c'], [/pale gold/, '#efd690'], [/white gold|platinum/, '#e3e5e8'], [/gunmetal/, '#5c5f66'], [/gold/, '#f0c254'], [/silver|chrome|steel/, '#dfe2e6'], [/black/, '#2a2a2e']];
  const metalOf = name => { const n = String(name || '').toLowerCase(); for (const [re, c] of METALS) if (re.test(n)) return c; return '#dfe2e6'; };
  // teeth: {all: true | false (canines only), dots: '' | 'diamond' | 'pink', frame: window frames, colour}
  function grillOf(name) {
    const n = String(name || '').toLowerCase();
    return {all: !/partial|canine/.test(n), dots: /pink/.test(n) && /bejewel|jewel|diamond/.test(n) ? 'pink' : /bejewel|diamond/.test(n) ? 'diamond' : '', frame: /window/.test(n), colour: metalOf(n)};
  }
  // nails: {colour, metal, clear}
  function polishOf(row) {
    const n = String(row.name || '').toLowerCase(), c = row.colour || (METALS.find(([re]) => re.test(n)) || [0, '#b3121f'])[1];
    return {colour: c, metal: /chrome|metal|gold|silver/.test(n) ? 0.85 : 0.05, clear: /clear|glossy soap|iridescent/.test(n)};
  }
  // piercings made here: [{type: 'ball' | 'ring' | 'bar', at: a place of the face}], from the zone the engine gives and the name
  function partsOf(row) {
    const n = row.name.toLowerCase(), g = row.group, side = g === 'browL' || g === 'earL' || /left/.test(n) ? 'L' : g === 'browR' || g === 'earR' || /right/.test(n) ? 'R' : 'L';
    const ring = /ring|hoop/.test(n), bar = /\bbar\b|barbell/.test(n), gem = /diamond|topaz|gem/.test(n) ? 'gem' : '';
    const out = [];
    if (g === 'nose') {
      if (/septum/.test(n)) { out.push({type: 'ring', at: 'septum'}); if (/nose &|nose and/.test(n)) out.push({type: 'ring', at: 'nostrilL'}); if (/stud/.test(n)) out.push({type: 'ball', at: 'nostrilL'}, {type: 'ball', at: 'nostrilR'}); }
      else if (/ring/.test(n) && /stud/.test(n)) out.push({type: 'ring', at: 'nostrilL'}, {type: 'ball', at: 'nostrilR', gem});
      else out.push({type: ring ? 'ring' : 'ball', at: 'nostril' + side, gem});
    } else if (g === 'browL' || g === 'browR') out.push({type: ring ? 'ring' : bar ? 'bar' : 'ball', at: 'brow' + side});
    else if (g === 'lips') {
      if (/medusa|philtrum/.test(n)) out.push({type: 'ball', at: 'medusa', gem});
      else if (/beauty|monroe/.test(n)) out.push({type: 'ball', at: 'monroe' + side, gem});
      else out.push({type: ring ? 'ring' : 'ball', at: 'lip', gem});
    } else if (g === 'earL' || g === 'earR' || /ear|lobe|helix|tragus|rook|conch/.test(n)) {
      const e = 'ear' + side;
      if (/rook/.test(n)) out.push({type: 'bar', at: e + 'rook'});
      else if (/tragus/.test(n)) out.push({type: 'ball', at: e + 'tragus', gem});
      else if (/helix/.test(n)) out.push({type: ring ? 'ring' : 'ball', at: e + 'helix', gem});
      else if (/conch|flat/.test(n)) out.push({type: 'ball', at: e + 'conch', gem});
      else out.push({type: ring ? 'ring' : 'ball', at: e + 'lobe', gem});
    }
    return out;
  }

  // ---- what the stage has
  const domBone = (o, i) => {
    const si = o.geometry.getAttribute('skinIndex'), sw = o.geometry.getAttribute('skinWeight'), B = o.skeleton && o.skeleton.bones; if (!si || !sw || !B) return null;
    let best = -1, k = 0; for (let c = 0; c < 4; c++) { const w = sw.getComponent(i, c); if (w > best) { best = w; k = si.getComponent(i, c); } }
    return {b: B[k], w: best};
  };
  const triOf = o => o.userData.sgIndex || (o.geometry.index && o.geometry.index.array) || null;
  function meshesIn(stage, withSlots) {
    const v = stage.v, out = [], slotRoots = new Set([...v.slots.values()].map(s => s.root));
    const walk = (o, inSlot) => { if (!inSlot && slotRoots.has(o)) { if (!withSlots) return; inSlot = true; } if (o.userData && o.userData.s3dCos) return;
      if (o.isSkinnedMesh && o.geometry && o.geometry.getAttribute('position') && triOf(o)) out.push(o); for (const c of o.children) walk(c, inSlot); };
    walk(v.base.root, false);
    if (withSlots) for (const s of v.slots.values()) if (s.root && !s.root.parent) walk(s.root, true);   // (a piece not under the body)
    return out;
  }
  const shows = o => { for (let x = o; x; x = x.parent) if (x.visible === false) return false; return true; };
  // the share of a mesh's points that a bone name rule holds (every third point is enough)
  function share(o, re) { const n = o.geometry.getAttribute('position').count; let on = 0, all = 0; for (let i = 0; i < n; i += 3) { const d = domBone(o, i); if (!d) return 0; all++; if (re.test(d.b.name || '')) on++; } return all ? on / all : 0; }
  // the final uv of point i (the map's own offset and repeat, KHR_texture_transform), into v
  function uvAt(o, i, v) {
    const a = o.geometry.getAttribute('uv'); if (!a) return null; v.fromBufferAttribute(a, i);
    const mat = [].concat(o.material || [])[0], m = mat && mat.map; if (m) { m.updateMatrix(); v.applyMatrix3(m.matrix); }
    return v;
  }
  // the teeth of a teeth mesh: triangles (three point numbers each) of the upper and lower teeth, the canines, the teeth one by one
  function teethOf(THREE, o) {
    const c = cache.get(o.geometry); if (c && c.teeth) return c.teeth;
    const T = triOf(o), uv = new THREE.Vector2(), n = o.geometry.getAttribute('position').count, tooth = new Int8Array(n), up = new Int8Array(n), can = new Int8Array(n);
    for (let i = 0; i < n; i++) { const d = domBone(o, i); if (!d || !TOOTH.test(d.b.name || '')) continue; const p = uvAt(o, i, uv); if (!p || p.y < TOOTH_V) continue; tooth[i] = 1; up[i] = /_Top$/.test(d.b.name) ? 1 : 0; can[i] = /Canine/.test(d.b.name) ? 1 : 0; }
    const out = {up: [], low: [], canUp: [], canLow: [], islands: []}, par = new Int32Array(n).map((_, i) => i);
    const root = x => { while (par[x] !== x) x = par[x] = par[par[x]]; return x; };
    for (let t = 0; t < T.length; t += 3) {
      const a = T[t], b = T[t + 1], d = T[t + 2]; if (!tooth[a] || !tooth[b] || !tooth[d]) continue;
      const U = up[a] + up[b] + up[d] >= 2; (U ? out.up : out.low).push(a, b, d); if (can[a] && can[b] && can[d]) (U ? out.canUp : out.canLow).push(a, b, d);
      par[root(b)] = root(a); par[root(d)] = root(a);
    }
    const box = new Map();
    for (const list of [out.up, out.low]) for (const i of list) { const r = root(i), p = uvAt(o, i, uv); let B = box.get(r); if (!B) box.set(r, B = [1e9, 1e9, -1e9, -1e9]); B[0] = Math.min(B[0], p.x); B[1] = Math.min(B[1], p.y); B[2] = Math.max(B[2], p.x); B[3] = Math.max(B[3], p.y); }
    out.islands = [...box.values()].filter(B => B[2] - B[0] > 0.01 && B[3] - B[1] > 0.01);
    cache.set(o.geometry, Object.assign(c || {}, {teeth: out}));
    return out;
  }
  // the nails of a skin mesh: the islands of one finger's last bone whose uv box all fingers share (the game paints every nail on one spot)
  function nailsOf(THREE, o) {
    const c = cache.get(o.geometry); if (c && c.nails) return c.nails;
    const T = triOf(o), n = o.geometry.getAttribute('position').count, tip = new Array(n), par = new Int32Array(n).map((_, i) => i), uv = new THREE.Vector2();
    const root = x => { while (par[x] !== x) x = par[x] = par[par[x]]; return x; };
    for (let i = 0; i < n; i++) { const d = domBone(o, i); tip[i] = d && d.w >= 0.9 && TIP.test(d.b.name || '') ? d.b.name : ''; }
    for (let t = 0; t < T.length; t += 3) { par[root(T[t + 1])] = root(T[t]); par[root(T[t + 2])] = root(T[t]); }
    const isl = new Map();
    for (let i = 0; i < n; i++) { const r = root(i); let I = isl.get(r); if (!I) isl.set(r, I = {bone: tip[i], ok: true, k: 0, b: [1e9, 1e9, -1e9, -1e9]}); if (!tip[i] || tip[i] !== I.bone) I.ok = false; I.k++; if (I.ok && uvAt(o, i, uv)) { I.b[0] = Math.min(I.b[0], uv.x); I.b[1] = Math.min(I.b[1], uv.y); I.b[2] = Math.max(I.b[2], uv.x); I.b[3] = Math.max(I.b[3], uv.y); } }
    const by = new Map();
    for (const [r, I] of isl) { if (!I.ok || I.k > 400 || I.k < 4) continue; const key = I.b.map(x => Math.round(x * 400)).join(','); if (!by.has(key)) by.set(key, {bones: new Set(), roots: []}); const g = by.get(key); g.bones.add(I.bone); g.roots.push(r); }
    const pick = new Set(); for (const g of by.values()) if (g.bones.size >= 4) for (const r of g.roots) pick.add(r);
    const out = []; for (let t = 0; t < T.length; t += 3) if (pick.has(root(T[t]))) out.push(T[t], T[t + 1], T[t + 2]);
    cache.set(o.geometry, Object.assign(c || {}, {nails: out}));
    return out;
  }

  // ---- parts of ours
  const mark = o => { o.userData.s3dCos = true; o.castShadow = false; o.receiveShadow = false; return o; };
  // a skinned copy of some triangles of mesh o (no index: the fit and the body sliders leave it alone), drawn just over them
  function overlay(THREE, o, tris, mat) {
    const g0 = new THREE.BufferGeometry(), src = o.geometry;
    for (const k of ['position', 'normal', 'uv', 'skinIndex', 'skinWeight']) { const a = src.getAttribute(k); if (a) g0.setAttribute(k, a); }
    g0.setIndex(tris); const g = g0.toNonIndexed(); g0.dispose();
    const m = mark(new THREE.SkinnedMesh(g, mat)); m.userData.s3dOn = o;
    m.bind(o.skeleton, o.bindMatrix); m.bindMode = o.bindMode; m.frustumCulled = false; m.renderOrder = (o.renderOrder || 0) + 1;
    m.position.copy(o.position); m.quaternion.copy(o.quaternion); m.scale.copy(o.scale);
    o.parent.add(m);
    return m;
  }
  // 2026-12-24 the stage draws the skin a little behind its place, so that clothes stand before it (ui/stage3d.js sink, 2 cm and more): what is laid on the
  // skin goes with it, just before it. Left where it was, the gold on the teeth came through the closed lips
  function sink(stage) {
    for (const m of stateOf(stage).objs) {
      const on = m.userData.s3dOn && [].concat(m.userData.s3dOn.material)[0]; if (!on) continue;
      m.material.polygonOffset = true; m.material.polygonOffsetFactor = 0; m.material.polygonOffsetUnits = (on.polygonOffset ? on.polygonOffsetUnits : 0) - 8;
    }
  }
  const over = (THREE, p) => new THREE.MeshStandardMaterial(Object.assign({polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -6}, p));
  // the grill's picture, in the teeth texture's own place (window frames: the tooth shows through; jewels: small bright dots)
  function grillMap(THREE, o, T, G) {
    const S = 512, cv = document.createElement('canvas'); cv.width = cv.height = S;
    const x = cv.getContext('2d'); if (!x) return null;
    x.fillStyle = G.colour; x.fillRect(0, 0, S, S);
    for (const B of T.islands) {
      const [u0, v0, u1, v1] = B.map(z => z * S), w = u1 - u0, h = v1 - v0;
      x.strokeStyle = 'rgba(70,45,10,.55)'; x.lineWidth = 2; x.strokeRect(u0 + 1, v0 + 1, w - 2, h - 2);   // the panels' seams
      if (G.frame) x.clearRect(u0 + w * 0.24, v0 + h * 0.26, w * 0.52, h * 0.48);
    }
    if (G.dots) {
      let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
      x.fillStyle = G.dots === 'pink' ? '#ff7fbf' : '#ffffff';
      for (const B of T.islands) { const [u0, v0, u1, v1] = B.map(z => z * S), k = Math.max(2, Math.round((u1 - u0) * (v1 - v0) / 160));
        for (let i = 0; i < k; i++) { x.beginPath(); x.arc(u0 + (u1 - u0) * (0.2 + 0.6 * rnd()), v0 + (v1 - v0) * (0.2 + 0.6 * rnd()), 1.7, 0, 7); x.fill(); } }
    }
    const t = new THREE.CanvasTexture(cv), m = [].concat(o.material || [])[0] && [].concat(o.material)[0].map;
    t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true;
    if (m) { t.offset.copy(m.offset); t.repeat.copy(m.repeat); t.center.copy(m.center); t.rotation = m.rotation; t.wrapS = m.wrapS; t.wrapT = m.wrapT; }   // drawn in the final uv: the same way from the raw uv as the game's own picture
    return t;
  }
  // a ring, a ball, a bar of metal (gem: a stone on the ball), at point p with the skin's normal nrm, up the face's up
  function made(THREE, part, metal, P) {
    const s = P.scale, mat = new THREE.MeshStandardMaterial({color: metal, metalness: 1, roughness: 0.2}), out = [];
    const gemMat = () => new THREE.MeshStandardMaterial({color: '#ffffff', metalness: 0.1, roughness: 0.02, emissive: '#2a2a33'});
    const ball = (at, r, m = mat) => { const g = new THREE.SphereGeometry(r * s, 12, 8).toNonIndexed(), b = mark(new THREE.Mesh(g, m)); b.position.copy(at); out.push(b); };
    if (part.type === 'ball') ball(P.p.clone().addScaledVector(P.n, 0.0006 * s), part.gem ? 0.0017 : 0.0014, part.gem ? gemMat() : mat);
    else if (part.type === 'bar') { const d = P.up.clone().multiplyScalar(0.0042 * s); ball(P.p.clone().add(d).addScaledVector(P.n, 0.0007 * s), 0.0013); ball(P.p.clone().sub(d).addScaledVector(P.n, 0.0007 * s), 0.0013); }
    else {
      const R = (P.big || 0.0042) * s, g = new THREE.TorusGeometry(R, 0.0007 * s, 6, 28).toNonIndexed(), r = mark(new THREE.Mesh(g, mat));
      const axis = new THREE.Vector3().crossVectors(P.n, P.up).normalize();
      if (axis.lengthSq() < 0.5) axis.set(1, 0, 0);
      r.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), axis);
      r.position.copy(P.p).addScaledVector(P.up, -R * 0.82).addScaledVector(P.n, R * 0.28);   // the top of the ring goes through the skin
      out.push(r);
    }
    for (const o of out) o.material.envMapIntensity = 1.2;
    return out;
  }
  // the face's places, from its bones and its skin (the points as drawn now): {p, n, up, scale} in the world, or null
  function face(THREE, stage) {
    const v = stage.v, B = v.base.bones, at = name => { const b = B.get(name); return b ? b.getWorldPosition(new THREE.Vector3()) : null; };
    const head = meshesIn(stage, false).filter(o => shows(o)).map(o => ({o, k: share(o, HEAD), n: o.geometry.getAttribute('position').count})).filter(x => x.k > 0.5).sort((a, b) => b.k * b.n - a.k * a.n)[0];   // (the biggest: small cards of the brows or lashes are the head's too)
    const eL = at('EarRig_L_Canal'), eR = at('EarRig_R_Canal'), hb = B.get('SKEL_Head'); if (!head || !eL || !eR || !hb) return null;
    const o = head.o, n = o.geometry.getAttribute('position').count, P = new Float32Array(n * 3), N = new Float32Array(n * 3), q = new THREE.Vector3();
    v.base.root.updateMatrixWorld(true);
    const nm = new THREE.Matrix3().getNormalMatrix(o.matrixWorld), na = o.geometry.getAttribute('normal');
    for (let i = 0; i < n; i++) { o.getVertexPosition(i, q).applyMatrix4(o.matrixWorld); q.toArray(P, i * 3); if (na) q.fromBufferAttribute(na, i).applyMatrix3(nm).normalize().toArray(N, i * 3); }
    const mid = eL.clone().add(eR).multiplyScalar(0.5), lat = eL.clone().sub(eR), scale = lat.length() / 0.147; lat.normalize();
    const up = new THREE.Vector3(0, 1, 0).addScaledVector(lat, -lat.y).normalize(), fwd = new THREE.Vector3().crossVectors(lat, up).normalize();
    const loc = i => { q.fromArray(P, i * 3).sub(mid); return [q.dot(lat), q.dot(up), q.dot(fwd)]; };
    // the nose tip: the most forward point on the middle line between the nose bone and 5 cm under it
    const nb = at('FB_Retargeting_Nose'), hn = nb ? nb.clone().sub(mid).dot(up) : 0.025 * scale; let tip = -1, best = -1e9;
    for (let i = 0; i < n; i++) { const [x, y, z] = loc(i); if (Math.abs(x) < 0.006 * scale && y < hn - 0.004 * scale && y > hn - 0.05 * scale && z > best) { best = z; tip = i; } }
    const T = tip >= 0 ? new THREE.Vector3().fromArray(P, tip * 3) : null;
    // the nearest point of the skin to a wish (side: only points on that side of the middle)
    // the skin point for a wish w: of the points within 4 mm (side: only that side of the middle), the nearest one that is seen from pref (no
    // skin in front of it that way: never the back of an ear fold), else the one that stands out most toward pref, else the nearest one; its
    // normal turned toward pref
    const snap = (w, side = 0, pref = null) => {
      if (!w) return null; let bi = -1, bd = 1e9; const R2 = (0.004 * scale) ** 2, near = [];
      for (let i = 0; i < n; i++) {
        if (side && Math.sign(loc(i)[0]) !== side) continue;
        const d = (P[i * 3] - w.x) ** 2 + (P[i * 3 + 1] - w.y) ** 2 + (P[i * 3 + 2] - w.z) ** 2; if (d < bd) { bd = d; bi = i; }
        if (pref && d < R2) near.push([d, i]);
      }
      if (bi < 0 || bd > (0.02 * scale) ** 2) return null;
      let at = bi;
      if (near.length) {
        const tube = (0.0015 * scale) ** 2, ahead = 0.0015 * scale, seen = i => { for (let j = 0; j < n; j++) { const x = P[j * 3] - P[i * 3], y = P[j * 3 + 1] - P[i * 3 + 1], z = P[j * 3 + 2] - P[i * 3 + 2], k = x * pref.x + y * pref.y + z * pref.z;
          if (k > ahead && x * x + y * y + z * z - k * k < tube) return false; } return true; };
        near.sort((a, b) => a[0] - b[0]);
        const vis = near.slice(0, 40).find(([, i]) => seen(i));
        at = vis ? vis[1] : near.reduce((m, [, i]) => (P[i * 3] * pref.x + P[i * 3 + 1] * pref.y + P[i * 3 + 2] * pref.z > P[m * 3] * pref.x + P[m * 3 + 1] * pref.y + P[m * 3 + 2] * pref.z ? i : m), near[0][1]);
      }
      const p = new THREE.Vector3().fromArray(P, at * 3), nn = new THREE.Vector3().fromArray(N, at * 3);
      const out = pref ? pref.clone() : p.clone().sub(mid).addScaledVector(fwd, -0.03 * scale);   // else from the middle of the head: the skin's outside
      if (nn.lengthSq() < 0.5 || nn.dot(out) < 0) nn.copy(nn.lengthSq() < 0.5 ? out : nn.negate()).normalize();
      return {p, n: nn, up: up.clone(), scale};
    };
    const dir = (a, b, c) => new THREE.Vector3().addScaledVector(lat, a).addScaledVector(up, b).addScaledVector(fwd, c).normalize();
    const off = (p, a, b, c) => p ? p.clone().addScaledVector(lat, a * scale).addScaledVector(up, b * scale).addScaledVector(fwd, c * scale) : null;
    const ear = s => ({lobe: at(`EarRig_${s}_Lobe`), top: at(`EarRig_${s}_Top`), inner: at(`EarRig_${s}_Inner`), canal: at(`EarRig_${s}_Canal`), side: at(`EarRig_${s}_Side`)});
    const L = ear('L'), R = ear('R'), lipU = at('FB_Retargeting_C_LipUpper'), lipL = at('FB_Retargeting_C_LipLower');
    const place = {
      nostrilL: () => snap(off(T, 0.0125, -0.009, -0.011), 1, dir(1, -0.2, 0.6)), nostrilR: () => snap(off(T, -0.0125, -0.009, -0.011), -1, dir(-1, -0.2, 0.6)),
      septum: () => { const s = snap(off(T, 0, -0.012, -0.007)); if (s) { s.n = fwd.clone().addScaledVector(up, -0.6).normalize(); s.big = 0.0045; } return s; },
      browL: () => snap(off(at('FB_Retargeting_L_EyebrowOuter'), 0.002, 0, 0.004), 1, dir(0.5, 0, 1)), browR: () => snap(off(at('FB_Retargeting_R_EyebrowOuter'), -0.002, 0, 0.004), -1, dir(-0.5, 0, 1)),
      medusa: () => snap(off(lipU, 0, 0.008, 0), 0, dir(0, 0, 1)), monroeL: () => snap(off(lipU, 0.011, 0.007, -0.003), 1, dir(0.3, 0, 1)), monroeR: () => snap(off(lipU, -0.011, 0.007, -0.003), -1, dir(-0.3, 0, 1)),
      lip: () => snap(off(lipL, 0, -0.006, 0), 0, dir(0, -0.3, 1)),
    };
    for (const [s, E, sg] of [['L', L, 1], ['R', R, -1]]) {
      const side = dir(sg, 0, 0.35);   // an ear is seen from its side, a little from the front
      place[`ear${s}lobe`] = () => snap(off(E.lobe, 0, -0.002, 0.002), sg, side);
      place[`ear${s}helix`] = () => snap(off(E.top, 0.002 * sg, -0.002, -0.002), sg, dir(sg, 0.5, 0.2));
      place[`ear${s}rook`] = () => E.inner && E.top ? snap(E.inner.clone().lerp(E.top, 0.55), sg, side) : null;
      place[`ear${s}tragus`] = () => snap(off(E.canal, 0, -0.001, 0.009), sg, dir(sg, 0, 0.6));
      place[`ear${s}conch`] = () => snap(E.canal && E.inner ? E.canal.clone().lerp(E.inner, 0.5).addScaledVector(lat, 0.002 * sg * scale) : null, sg, side);
    }
    return {place, bone: hb, scale};
  }

  // ---- the teeth picture: the teeth alone, from the front, drawn by the stage's own renderer into a small picture (the lips stay closed)
  function teethPicture(stage, s) {
    const v = stage.v, THREE = stage.THREE; if (!s.teeth || !v || !v.renderer || !v.scene) return '';
    const {mesh, parts} = s.teeth, r = v.renderer, cv = r.domElement, W = cv.width, H = cv.height; if (!W || !H) return '';
    v.base.root.updateMatrixWorld(true);
    // framed on the teeth themselves (all of them, also for a partial grill: one sees where it sits), as drawn now
    const T = teethOf(THREE, mesh), box = new THREE.Box3(), q = new THREE.Vector3();
    for (const i of [...T.up, ...T.low]) box.expandByPoint(mesh.getVertexPosition(i, q).applyMatrix4(mesh.matrixWorld));
    if (box.isEmpty()) box.setFromObject(mesh, true);
    const c = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3()), k0 = Math.min(W, H * 1.6), f = k0 / 1.6 / H, fov = 28;
    const need = Math.max(size.y * 1.5, size.x * 1.25 / 1.6) / f, d = need / 2 / Math.tan(THREE.MathUtils.degToRad(fov / 2));
    const cam = new THREE.PerspectiveCamera(fov, W / H, 0.005, 5); cam.position.set(c.x, c.y + d * 0.12, c.z + d); cam.lookAt(c.x, c.y, c.z);
    const lights = []; v.scene.traverse(o => { if (o.isLight) { lights.push(o); o.layers.enable(LAYER); } });
    const on = [mesh, ...parts]; for (const o of on) o.layers.enable(LAYER);
    cam.layers.set(LAYER);
    const bg = v.scene.background, cc = r.getClearColor(new THREE.Color()), ca = r.getClearAlpha();
    let url = '';
    try {
      v.scene.background = null; r.setClearColor(0x000000, 0); r.render(v.scene, cam);
      const pic = document.createElement('canvas'), k = Math.min(W, H * 1.6); pic.width = 320; pic.height = 200;
      pic.getContext('2d').drawImage(cv, (W - k) / 2, (H - k / 1.6) / 2, k, k / 1.6, 0, 0, 320, 200);
      url = pic.toDataURL('image/png');
    } catch { url = ''; } finally {
      v.scene.background = bg; r.setClearColor(cc, ca);
      for (const o of on) o.layers.disable(LAYER); for (const o of lights) o.layers.disable(LAYER);
      try { v.render(); } catch { /* the stage draws again by itself */ }
    }
    return url;
  }
  function inset(stage, s, on) {
    if (!stage.root) return;
    if (!on || !s.pic) { if (s.box) s.box.hidden = true; return; }
    if (!s.box) {
      const b = s.box = document.createElement('figure'); b.className = 's3d-cos-teeth'; b.setAttribute('role', 'img');
      b.style.cssText = 'position:absolute;left:50%;transform:translateX(-50%);bottom:104px;z-index:3;margin:0;width:min(190px,42%);padding:6px 6px 4px;border-radius:14px;background:rgba(18,14,24,.72);border:1px solid rgba(255,255,255,.14);pointer-events:none;box-sizing:border-box';
      const i = document.createElement('img'); i.alt = ''; i.style.cssText = 'display:block;width:100%;height:auto;border-radius:9px';
      const t = document.createElement('figcaption'); t.style.cssText = 'font:500 11px/1.3 system-ui,sans-serif;color:rgba(255,245,250,.85);margin-top:4px';
      b.append(i, t); stage.root.appendChild(b);
    }
    const W = words(), name = s.teeth && s.teeth.name || '';
    s.box.firstChild.src = s.pic; s.box.lastChild.textContent = W.cosTeethPic || ''; s.box.setAttribute('aria-label', (W.cosTeethPic || '') + (name ? ' ' + name : '')); s.box.hidden = false;
  }

  // ---- 2026-12-23 (ROUND4 #26) beards: their strands were drawn as hard black lines (the game shows soft short hair). The strands of a beard
  // piece get soft edges (as brows have) and are a little thinner and see-through at their ends; once per material
  const SOFT = {wide: 0.7, alpha: 0.8};
  function softBeards(stage) {
    const v = stage.v; let n = 0; if (!v || !v.slots) return 0;
    for (const [k, s] of v.slots) {
      const beard = (stage.slotOf ? stage.slotOf(k) : '') === 'beard';
      s.root && s.root.traverse(o => {
        if (!o.isLineSegments2 || !(beard || /beard/i.test(o.name || ''))) return;
        for (const m of [].concat(o.material || [])) { if (!m || m.userData.cosSoft) continue; m.userData.cosSoft = true;
          m.alphaToCoverage = true; m.linewidth *= SOFT.wide; if (m.userData.s3dWide) m.userData.s3dWide *= SOFT.wide; m.opacity = SOFT.alpha; m.transparent = true; m.needsUpdate = true; n++; }
      });
    }
    return n;
  }

  // the barber's beards whose model on the figure is plainly not the shape the game shows (contact sheet of 2026-12-23 beside the Game8
  // pictures, SP helpers/cosfig/pics/beards-sheet*.jpg): the page says so under the figure. Close enough: Friendly Mutton Chops, Patchy Chevron &
  // Goatee, Half Horseshoe Mustache
  const BEARD_UNLIKE = new Set(['673142a6', '35c8dfd6', '43987b75', '96d6a1f0', 'd1259691', 'df1c327e', '8b570c29', 'd09f1c74', 'b0af6339', '8806044f', 'aa57d686']);
  // (2026-12-23 later: cut from the full beard, Chevron Mustache, Light Growth and Medium Growth are close on his own head: no line for them
  // there; over another person's head the strands are not fitted to it: the line stays for all 11)
  const CLOSE = new Set(['673142a6', 'd1259691', 'df1c327e']);
  const beardUnlike = (id, own = true) => { const k = String(id || '').toLowerCase(); return BEARD_UNLIKE.has(k) && !(own && CLOSE.has(k)); };

  // ---- 2026-12-23 (#26) the barber's beards in their own shape: the story's Full beard (dd236196, strands with their roots on the face) cut to
  // the zones, length and density the game's picture of each one shows (Game8, the contact sheet beside the figure). Zones in the head's own
  // space from its bones and skin: mous(tache), soul (patch), chin, jaw, cheek, side(burns), neck. [density 0..1, length 0..1] per zone
  const FULL = 'dd236196', ALL = (d, l, nk = d * 0.5) => ({mous: [d, l], soul: [d, l], chin: [d, l], jaw: [d, l], cheek: [d, l], side: [d, l], neck: [nk, l]});
  const SHAPES = {
    '673142a6': {mous: [1, 0.55]},                                                        // Chevron Mustache
    '35c8dfd6': ALL(0.55, 0.12), '43987b75': ALL(0.8, 0.18), '96d6a1f0': ALL(0.6, 0.14), '8806044f': ALL(0.45, 0.08), 'b0af6339': ALL(0.7, 0.16),
    'd1259691': ALL(0.8, 0.32), 'df1c327e': ALL(0.9, 0.5),
    '8b570c29': {mous: [0.9, 0.45], soul: [0.9, 0.4], chin: [0.9, 0.45], jaw: [0.7, 0.35], cheek: [0.45, 0.25]},   // Wispy Horseshoe & Growth
    'd09f1c74': {mous: [0.45, 0.1], soul: [0.8, 0.3], chin: [0.95, 0.35]},             // Pencil Mustache & Chin Apron
    'aa57d686': {mous: [0.7, 0.14], soul: [0.7, 0.14], chin: [0.7, 0.14], jaw: [0.7, 0.14], cheek: [0.3, 0.1]},   // Shaped Stubble
    // (2026-12-23 lead, seen live on Dre'Quan's face: Royale was a wild full beard down to the chest, Heavy Growth a thin line along the jaw, the
    // Chin Patch a mustache alone. The game's own names of their models: beardgoatee_mr1_001_straight_l02, beardfull_mr1_008_straight_l05; the
    // Chin Patch wears the mustache's two kits and one more, engine/barber_shop.py WORN. No game picture of them, so no line about one)
    '33f2e31e': {mous: [0.9, 0.2], soul: [0.9, 0.2], chin: [0.95, 0.26]},              // Royale
    '195a26f5': ALL(1, 0.62),                                                            // Heavy Growth
    '96ca28cb': {mous: [1, 0.5], soul: [0.95, 0.3], chin: [0.6, 0.18]},                // Half Horseshoe & Chin Patch
  };
  const beardSource = id => (SHAPES[String(id || '').toLowerCase()] ? FULL : null);
  // 2026-12-23 (lead, seen live: Jason's mustache, then a hoodie: a neck beard grew under it and "RangeError: offset is out of bounds"):
  // stage3d-hair.js makes the strands new for every collar, a few more or fewer, so the full beard is kept with the strands it was read from
  const whole = m => { const d = m.geometry.attributes.instanceStart.data, U = m.userData; if (U.cosGeo !== m.geometry) { U.cosGeo = m.geometry; U.cosOrig = d.array.slice(); U.cosInfo = null; } return U.cosOrig; };
  function beardWhole(stage) {   // the full beard as loaded again (no shape asked for)
    const s = stage.v && stage.v.slots && stage.v.slots.get(FULL); if (!s) return;
    s.root.traverse(m => { const st = m.isLineSegments2 && m.geometry.attributes.instanceStart; if (st && st.data && m.userData.cosGeo === m.geometry) { st.data.array.set(m.userData.cosOrig); st.data.needsUpdate = true; } });
  }
  const LONG = 0.03;                                                                    // the longest strand kept (m), at length 1
  function beardShape(THREE, stage, shape) {
    const v = stage.v, s = v.slots.get(FULL); if (!s || !shape) return 0;
    const B = v.base.bones, at = n => { const b = B.get(n); return b ? b.getWorldPosition(new THREE.Vector3()) : null; };
    const eL = at('EarRig_L_Canal'), eR = at('EarRig_R_Canal'), lu = at('FB_Retargeting_C_LipUpper'), ll = at('FB_Retargeting_C_LipLower'), nose = at('FB_Retargeting_Nose');
    if (!eL || !eR || !lu || !ll || !nose) return 0;
    const mid = eL.clone().add(eR).multiplyScalar(0.5), lat = eL.clone().sub(eR), sc = lat.length() / 0.147; lat.normalize();
    const up = new THREE.Vector3(0, 1, 0).addScaledVector(lat, -lat.y).normalize(), fwd = new THREE.Vector3().crossVectors(lat, up).normalize();
    const H = q => { const d = q.clone().sub(mid); return [d.dot(lat) / sc, d.dot(up) / sc, d.dot(fwd) / sc]; };
    const yU = H(lu)[1], yL = H(ll)[1], yN = H(nose)[1] - 0.03;                          // upper lip, lower lip, under the nose
    const zone = (x, y) => { const ax = Math.abs(x);
      if (y < yL - 0.07) return 'neck';
      if (y >= yU - 0.004 && y <= yN && ax < 0.032) return 'mous';
      if (y < yL && y >= yL - 0.014 && ax < 0.012) return 'soul';
      if (y < yL - 0.014 && ax < 0.026) return 'chin';
      if (y < (yU + yL) / 2) return ax < 0.026 ? 'chin' : 'jaw';
      if (y < yN + 0.03) return ax > 0.05 ? 'side' : ax > 0.03 ? 'cheek' : 'mous';
      return 'side'; };
    // each strand from its root: a segment whose start is the end of the one before goes on that strand; per segment the zone of its
    // strand's root, the length along the strand to its end, and one number of its root for the density (made once per loaded beard)
    const hide = mid.clone(), A = new THREE.Vector3(), Z = new THREE.Vector3(), R = new THREE.Vector3(), inv = new THREE.Matrix4();
    let kept = 0;
    s.root.updateMatrixWorld(true);
    s.root.traverse(m => {
      if (!m.isLineSegments2) return;
      const g = m.geometry, st = g.attributes.instanceStart; if (!st || !st.data) return;
      st.data.array.set(whole(m));                                                      // (always from the full beard as loaded)
      const arr = st.data.array, stride = st.data.stride, off = st.offset, n = st.count, W = m.matrixWorld; inv.copy(W).invert();
      let info = m.userData.cosInfo;
      if (!info || info.n !== n) {
        const zn = new Array(n), cum = new Float32Array(n), rh = new Float32Array(n); let px = NaN, py = NaN, pz = NaN, c = 0, z = 'side', h = 0;
        for (let i = 0; i < n; i++) {
          const j = i * stride + off, sx = arr[j], sy = arr[j + 1], sz = arr[j + 2], ex = arr[j + 3], ey = arr[j + 4], ez = arr[j + 5];
          if (!(Math.abs(sx - px) < 1e-6 && Math.abs(sy - py) < 1e-6 && Math.abs(sz - pz) < 1e-6)) {        // a new strand: its root
            R.set(sx, sy, sz).applyMatrix4(W); const [x, y] = H(R); z = zone(x, y); c = 0;
            h = (((Math.floor(R.x / 0.0015) * 73856093) ^ (Math.floor(R.y / 0.0015) * 19349663) ^ (Math.floor(R.z / 0.0015) * 83492791)) >>> 0) % 1000 / 1000; }
          A.set(sx, sy, sz).applyMatrix4(W); Z.set(ex, ey, ez).applyMatrix4(W); c += A.distanceTo(Z) / sc;
          zn[i] = z; cum[i] = c; rh[i] = h; px = ex; py = ey; pz = ez;
        }
        info = m.userData.cosInfo = {n, zn, cum, rh};
      }
      const hl = hide.clone().applyMatrix4(inv);
      for (let i = 0; i < n; i++) {
        const zs = shape[info.zn[i]], keep = !!zs && info.rh[i] < zs[0] && info.cum[i] <= zs[1] * LONG;
        if (!keep) { const j = i * stride + off; arr[j] = arr[j + 3] = hl.x; arr[j + 1] = arr[j + 4] = hl.y; arr[j + 2] = arr[j + 5] = hl.z; } else kept++;
      }
      st.data.needsUpdate = true; if (g.computeBoundingSphere) g.computeBoundingSphere();
    });
    return kept;
  }

  // ---- put them on (after setLook placed the look's meshes)
  function clear(s) {
    for (const o of s.objs) { try { o.parent && o.parent.remove(o); o.geometry && o.geometry.dispose(); for (const m of [].concat(o.material || [])) m && m.dispose && m.dispose(); } catch { /* gone */ } }
    for (const t of s.tex) { try { t.dispose(); } catch { /* gone */ } }
    s.objs = []; s.tex = []; s.teeth = null; s.pic = '';
  }
  function on(stage, w) {
    const t0 = performance.now(), s = stateOf(stage), out = {shown: [], missing: [], why: {}, ms: 0, heels: heels(stage), beards: softBeards(stage)};
    if (!(w && w.rows && w.rows.some(r => r.kind === 'beard'))) beardWhole(stage);
    clear(s);
    const v = stage.v, THREE = stage.THREE;
    if (!w || !w.rows || !w.rows.length || !v || !v.base || !THREE) { inset(stage, s, false); s.rows = []; return out; }
    s.rows = w.rows;
    if (!s.seen && stage.el && stage.el.addEventListener) { s.seen = true; stage.el.addEventListener('stage3d-body', () => { try { if (s.rows.length) on(stage, {rows: s.rows, models: []}); } catch { /* as it was */ } }); }
    const miss = (id, why) => { out.missing.push(id); out.why[id] = why; };
    let F; const faceOnce = () => (F === undefined ? (F = face(THREE, stage)) : F);
    const gloves = [...v.slots.keys()].some(k => (stage.slotOf ? stage.slotOf(k) : '') === 'gloves' && !(stage.hidden && stage.hidden.has(k)));
    for (const r of w.rows) {
      try {
        if (r.kind === 'teeth') {
          const o = meshesIn(stage, false).filter(shows).map(m => ({m, k: share(m, TOOTH)})).filter(x => x.k > 0.4).sort((a, b) => b.k - a.k)[0];
          if (!o) { miss(r.id, 'body'); continue; }
          const G = grillOf(r.name), T = teethOf(THREE, o.m), tris = G.all ? [...T.up, ...T.low] : [...T.canUp, ...T.canLow];
          if (!tris.length) { miss(r.id, 'body'); continue; }
          const map = grillMap(THREE, o.m, T, G), mat = over(THREE, {color: map ? '#ffffff' : G.colour, map, metalness: 1, roughness: G.dots ? 0.2 : 0.28, alphaTest: G.frame ? 0.5 : 0, transparent: false});
          if (map) { s.tex.push(map); if (G.dots) { mat.emissiveMap = map; mat.emissive = new THREE.Color(G.dots === 'pink' ? '#401a2c' : '#2a2a2a'); } }
          const m = overlay(THREE, o.m, tris, mat); s.objs.push(m); s.teeth = {mesh: o.m, parts: [m], name: r.name}; out.shown.push(r.id);
        } else if (r.kind === 'nails') {
          if (gloves) { miss(r.id, 'gloves'); continue; }
          const P = polishOf(r), list = meshesIn(stage, true).filter(shows).map(m => ({m, t: nailsOf(THREE, m)})).filter(x => x.t.length);
          if (!list.length) { miss(r.id, 'body'); continue; }
          for (const x of list) s.objs.push(overlay(THREE, x.m, x.t, over(THREE, {color: P.colour, metalness: P.metal, roughness: 0.16, transparent: P.clear, opacity: P.clear ? 0.45 : 1})));
          out.shown.push(r.id);
        } else if (r.kind === 'piercings') {
          if (v.slots.has(r.id)) { out.shown.push(r.id); continue; }        // the shop's own model (setLook drew it like a piece)
          const Fc = faceOnce(), parts = partsOf(r); if (!Fc || !parts.length) { miss(r.id, 'body'); continue; }
          const metal = metalOf(r.name), inv = new THREE.Matrix4().copy(Fc.bone.matrixWorld).invert(); let k = 0;
          for (const part of parts) {
            const P = Fc.place[part.at] ? Fc.place[part.at]() : null; if (!P) continue;
            for (const o of made(THREE, part, metal, P)) { o.applyMatrix4(inv); Fc.bone.add(o); s.objs.push(o); k++; }   // on the head's bone: it follows the head
          }
          if (k) out.shown.push(r.id); else miss(r.id, 'body');
        } else if (r.kind === 'beard') {                                     // 2026-12-23 (#26) the barber's beard in its own shape
          const sh = SHAPES[r.id], k = sh ? beardShape(THREE, stage, sh) : 0; if (k) out.shown.push(r.id); else miss(r.id, 'body');
        } else miss(r.id, 'none');                                           // make-up, toe nails: the figure has no layer for them
      } catch (e) { miss(r.id, 'body'); try { console.warn('3D cosmetics:', e); } catch { /* no console */ } }
    }
    if (s.teeth && stage.viewName === 'teeth') { s.pic = teethPicture(stage, s); inset(stage, s, true); } else inset(stage, s, false);
    try { v.render(); } catch { /* drawn with the next frame */ }
    out.ms = Math.round(performance.now() - t0);
    return out;
  }

  // ---- the camera
  function viewPose(stage, name, put, fit) {
    if (name !== 'teeth') return null;
    const v = stage.v, THREE = stage.THREE, B = v && v.base && v.base.bones; if (!B) return null;
    const p = n => { const b = B.get(n); return b ? b.getWorldPosition(new THREE.Vector3()) : null; };
    const a = p('FB_Retargeting_C_LipUpper'), b = p('FB_Retargeting_C_LipLower'), c = a && b ? a.add(b).multiplyScalar(0.5) : p('FB_Teeth_Main_Top');
    if (!c) return null;
    return put(c, [0.1, 0.02, 1], fit(0.2, 0.24));   // the mouth with the nose and the chin
  }
  function viewed(stage, name) {
    const s = states.get(stage); if (!s) return;
    if (name === 'teeth' && s.teeth) { if (!s.pic) s.pic = teethPicture(stage, s); inset(stage, s, true); } else inset(stage, s, false);
  }
  function words(lang) {
    const all = window.STAGE3D_COS_COPY || {}, l = lang || document.documentElement.lang || 'en', k = l === 'zh-CN' ? 'zh' : l;
    return Object.assign({}, all.en || {}, all[k] || {});
  }

  // ---- 2026-12-23 (ROUND4 #25 / FIGURE-2) colours: the pieces whose index tint is plainly not the one colour their game name says (16 of the
  // 3,659 tinted pieces with a colour word, SP helpers/cosfig/colours2.py: one-colour names only, no pattern, no second colour); they take the
  // colour of their name. Two of the 18 found stay as they are (a print, a sole of three colours)
  // 2026-12-23 (BODY2) + gray (Lightweight Tactical Boots (Gray): tint 70,63,57, drawn brown) and, for pieces drawn from their own grey picture
  // (no tint; SP helpers/body2/colours3.py, 136 one-colour names checked, 7 grey instead of the colour named): light tints, as they multiply the picture
  const NAMED = {white: [226, 226, 222], black: [28, 28, 30], green: [74, 92, 52], paleblue: [170, 200, 230], orange: [212, 112, 42], gray: [120, 120, 122], greenpic: [200, 255, 150], navypic: [150, 170, 255]};
  const TINT = {lucia: {'e3231e16': 'gray', '29c7452c': 'greenpic', '3421f55b': 'greenpic', '8a534493': 'greenpic', '4365f09f': 'paleblue', '6627373d': 'paleblue', '820c0c66': 'white', '855dac36': 'white', '8b1194e4': 'white', '91305748': 'white', 'a2cee74c': 'black', 'bcd8c607': 'green'},
    jason: {'0284d4c7': 'gray', '5f119040': 'paleblue', '48fc8111': 'navypic', '0f59a2b6': 'green', '0fbc8536': 'white', '67350368': 'white', 'baa06fdc': 'black', 'bdbccad3': 'black', 'c46081c8': 'white', 'd2fd9462': 'white', 'f76cd06d': 'orange'}};
  const tint = (who, id, t) => { const k = TINT[who] && TINT[who][String(id || '').toLowerCase()]; return k ? NAMED[k].slice() : t; };
  // 2026-12-23 shoes with a heel: the feet stand in them (stage3d-fit.js raised). True only when a worn pair is made for a raised foot and this
  // body's feet cannot be turned into it (a body without those bones): then the page says that the figure stands flat
  function heels(stage) {
    const F = window.Stage3DFit, v = stage.v; if (!F || !F.high || !F.raised || !v || !v.slots) return false;
    try { return [...v.slots].some(([k, s]) => s.root && !s.hidden && !(stage.hidden && stage.hidden.has(k)) && (stage.slotOf ? stage.slotOf(k) : '') === 'feet' && F.high(s.root) && !(F.raised(stage.THREE, v, s.root) > 0)); } catch { return false; }
  }

  window.Stage3DCos = {want, on, sink, viewPose, viewed, words, tint, heels, beardUnlike, beardSource, _t: {grillOf, polishOf, partsOf, metalOf, teethOf, nailsOf, overlay, face, TOOTH_V}};
})();
