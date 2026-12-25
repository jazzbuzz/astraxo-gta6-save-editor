'use strict';
// How the clothes sit on the 3D figure (Outfit Studio 2, 2026-12-16). Astra XO, GPL-3.0. The owner: "I need everything to
// fit perfect on the body". Load as a classic script after ui/stage3d.js (<script defer src="stage3d-fit.js">); the stage
// uses window.Stage3DFit when it is there and draws as before when it is not.
//
// What it does, each against a fault the fit audit measured (research outfit-studio-2026-12-16\fit\NOTES.md):
//   cull(v, opt)     the game's layer masks, as viewer3d.js cull() applies them, with four changes: a piece the masks take
//                    away whole no longer cuts the skin under it (bare feet cut open under trousers, fault B); shoes and
//                    boots are never taken away whole; the triangles another piece covers (cover) and hair under a hat
//                    (hats) are not drawn; the kept triangles go to the front of the mesh's own index (draw range), so no
//                    new buffer is made on the graphics card per change.
//   cover(v, run)    clothes over clothes where the masks stop short (fault E): per vertex, 1 where another worn piece's
//                    surface lies over it. In small slices (never a long task); cached per pair of files.
//   layers(v)        each piece drawn a little deeper for every layer of clothing over it, the skin one step more (fault D;
//                    the stage turns the metres into a depth offset for the camera's distance)
//   hats(v, opt)     strand hair (and mesh hair) under hats, helmets and masks is not drawn (fault A)
//   raised(THREE, v, root)  shoes with a heel: how far the foot goes down in them (2026-12-23, see there); stand() turns the feet into them
//   feet(THREE, v)   the feet of tights and socks hang on the skin's foot bones and lie on the foot (2026-12-25, see there): they go into a shoe with a heel
//   footDepth(THREE, v, most), footUp(material)  the foot is drawn only as deep as in a shoe alone, whatever is worn over the leg (2026-12-25, see there)
//   whole(v, opt)    another person's look: its body whole and in one skin colour (2026-12-22, see there)
//   skin(v, tone)    the body's skin in the colour the game gives it (2026-12-23 Match body to face, see there); null: as whole() left it
//   standIn(v, THREE, need)  never bare: a plain top and shorts drawn on the skin where nothing covers chest or hips; each skin drawn (also a torso
//                    of another body) its own, the skin under it not drawn (2026-12-25)
//   bare(v, opt)     which of chest and hips nothing drawn covers (by slot, by the masks, by the cover pass)
//
// cover() and layers() come from Save Garage by NotHGM (https://github.com/NotHGM/save-garage), GPL-3.0 with
// the terms in NOTICE-SaveGarage, changed: ui/wardrobe/viewer.js coverAll / shellOf / covered and layering() of 1.63.1
// (here on our viewer3d.js 1.56, which has no sgCover in its cull, and with a depth offset instead of a shader inset).
// ui/sg3d/viewer3d.js stays byte for byte as Save Garage wrote it.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
(function () {
  if (window.Stage3DFit) return;

  const meshesOf = root => { const out = []; if (root && root.traverse) root.traverse(o => { if (o.isMesh) out.push(o); }); return out; };
  // a garment's layer mask: 64 hex digits, bit n-1 for region n (as viewer3d's maskBits)
  const bitsCache = new Map();
  function maskBits(mask) {
    let out = bitsCache.get(mask);
    if (out) return out;
    out = new Uint8Array(256);
    if (typeof mask === 'string' && /^[0-9a-f]{1,64}$/i.test(mask)) {
      for (let n = 1; n < 256; n++) {
        const bit = n - 1, i = bit >> 2;
        if (i < mask.length && (parseInt(mask[mask.length - 1 - i], 16) >> (bit & 3)) & 1) out[n] = 1;
      }
    }
    if (bitsCache.size < 4096) bitsCache.set(mask, out);
    return out;
  }
  const realMask = h => Array.isArray(h) && typeof h[1] === 'string' && /[1-9a-f]/i.test(h[1]);
  // each vertex's body region (COLOR_1's first byte), read once per attribute
  function regions(g) {
    const reg = g.getAttribute('color_1');
    if (!reg) return null;
    const U = g.userData || (g.userData = {});
    if (U.s3dReg && U.s3dReg.v === reg.version && U.s3dReg.a === reg) return U.s3dReg.r;
    const r = new Uint8Array(reg.count);
    for (let i = 0; i < reg.count; i++) r[i] = Math.round(reg.getX(i) * 255);
    U.s3dReg = {a: reg, v: reg.version, r};
    return r;
  }

  // ---- the cull. opt.whole(key) false: that piece is never taken away whole (shoes and boots). opt.near(mesh, keys) (2026-12-25, stage3d.js nearTo): a function(a, b, c) for the
  // triangles of a mesh of the body, true where the cloth of these pieces lies over it and nobody can look at it past that cloth. The last word on every hole: skin is only left out where cloth is, whatever a mask, a cover or a
  // rule says (the owner, with a picture of the hips cut away round a string: "Some parts are still like this broken"). Answers {gone: [keys]}
  function cull(THREE, v, opt = {}) {
    const whole = typeof opt.whole === 'function' ? opt.whole : () => true;
    const owners = [];
    if (v.base && v.base.root) owners.push({root: v.base.root, base: true, hides: [], meshes: null});
    for (const [k, s] of v.slots) if (!s.hidden) owners.push({root: s.root, key: k, hides: Array.isArray(s.hides) ? s.hides.filter(Array.isArray) : [], lies: s.lies instanceof Map ? s.lies : null, meshes: null});
    // the grey stand-in hangs under the body but is not skin: standIn() alone shows or hides it (a cull after a pose or a
    // body shape change showed it again under the clothes, review 2026-12-16)
    for (const o of owners) o.meshes = meshesOf(o.root).filter(m => m.geometry && m.geometry.index && !m.userData.s3dStandIn);
    const maskFor = (own, layer, from) => {
      let hide = null;
      for (const x of from) if (x !== own && !(skip.has(x) && skip.get(x).has(own))) for (const h of x.hides) if (h[0] === layer && realMask(h)) {
        const b = maskBits(h[1]);
        hide ||= new Uint8Array(256);
        for (let n = 1; n < 256; n++) hide[n] |= b[n];
      }
      return hide;
    };
    // 2026-12-22: the points of a mesh that a piece whose mask names it really lies on (stage3d.js cover): only there it is left
    // out. null: a piece without that answer is among them, so its masks count whole, as the game has them
    const liesOn = (own, o, layer, from) => {
      let all = null, one = null;
      for (const x of from) if (x !== own && !(skip.has(x) && skip.get(x).has(own)) && x.hides.some(h => h[0] === layer && realMask(h))) {
        const l = x.lies && x.lies.get(o);
        if (!l) return null;
        if (!one) one = l; else { if (!all) all = one.slice(); for (let i = 0; i < l.length; i++) all[i] |= l[i]; }
      }
      return all || one;
    };
    // two pieces that mask each other (boots and trousers: the boots' shaft under the trousers, the trousers' leg under the
    // boots): both masks together cut a hole through both, and the skin shows (fit audit C, Jason's tactical outfit). The
    // game draws one over the other; here the one the other hides more of is the inner one and cuts nothing of the outer
    const skip = new Map();                     // owner -> the owners its masks leave alone
    const share = (x, y) => {                   // the share of y's triangles x's masks hide
      let all = 0, hid = 0;
      for (const o of y.meshes) {
        const layer = o.userData.sgLayer, r = layer ? regions(o.geometry) : null, list = o.userData.sgIndex || o.geometry.index.array;
        all += list.length / 3;
        const hide = r ? maskFor(y, layer, [x]) : null;
        if (hide) for (let t = 0; t < list.length; t += 3) if (hide[r[list[t]]] && hide[r[list[t + 1]]] && hide[r[list[t + 2]]]) hid++;
      }
      return all ? hid / all : 0;
    };
    const layersOf = x => new Set(x.meshes.map(o => o.userData.sgLayer).filter(Boolean));
    const names = (x, y) => { const L = layersOf(y); return x.hides.some(h => L.has(h[0]) && realMask(h)); };
    const pieces = owners.filter(o => !o.base);
    for (let i = 0; i < pieces.length; i++) for (let j = i + 1; j < pieces.length; j++) {
      const a = pieces[i], b = pieces[j];
      if (!names(a, b) || !names(b, a)) continue;
      const ab = share(a, b), ba = share(b, a), inner = ba > ab ? a : b, outer = inner === a ? b : a;
      if (!skip.has(inner)) skip.set(inner, new Set());
      skip.get(inner).add(outer);
    }
    // pass 1: the share of each piece's triangles the others' masks leave; a piece left under half in every mesh is gone
    for (const own of owners) {
      if (own.base || !own.meshes.length || !whole(own.key)) continue;
      let left = 0;
      for (const o of own.meshes) {
        const layer = o.userData.sgLayer, r = layer ? regions(o.geometry) : null, hide = r ? maskFor(own, layer, owners) : null;
        if (!hide) { left++; continue; }
        const all = o.userData.sgIndex || o.geometry.index.array;
        let byMask = 0;
        for (let t = 0; t < all.length; t += 3) if (hide[r[all[t]]] && hide[r[all[t + 1]]] && hide[r[all[t + 2]]]) byMask++;
        if ((all.length / 3 - byMask) * 3 >= all.length * 0.5) left++;
      }
      own.gone = left === 0;
    }
    // pass 2: the masks of the pieces still drawn only (a piece that is gone cuts nothing), and what is covered
    const from = owners.filter(o => !o.gone), gone = [];
    for (const own of owners) {
      for (const o of own.meshes) {
        const g = o.geometry, U = o.userData, layer = U.sgLayer;
        if (!U.sgIndex) U.sgIndex = g.index.array.slice();
        const all = U.sgIndex;
        if (g.index.array === all || g.index.array.length !== all.length) g.setIndex(new THREE.BufferAttribute(all.slice(), 1));   // an older cull's short index; 2026-12-25 never the whole list itself (viewer3d's own cull draws it): what is cut below is written in place
        const r = layer ? regions(g) : null, hide = r ? maskFor(own, layer, from) : null;
        const c1 = U.s3dCover instanceof Uint8Array && U.s3dCover.length === g.getAttribute('position').count ? U.s3dCover : null;
        const c2 = U.s3dHat instanceof Uint8Array && U.s3dHat.length === g.getAttribute('position').count ? U.s3dHat : null;
        const c3 = U.s3dNeck instanceof Uint8Array && U.s3dNeck.length === g.getAttribute('position').count ? U.s3dNeck : null;      // (2026-12-24 the head's own neck, where it stands out of a collar: stage3d.js coverHides)
        o.visible = U.sgHidden !== true && U.s3dNone !== true && !own.gone;   // s3dNone: stage3d-hair.js
        const near = own.base && layer && (hide || c1 || c3) && typeof opt.near === 'function' ? opt.near(o, from.map(x => x.key).filter(Boolean)) : null;
        if (!near) tuckOn(g, c1 && c1.tuck || null);          // (the body: only the foot in a shoe with a heel, footIn; and what near says, below)
        if (!hide && !c1 && !c2 && !c3) {
          if (U.s3dCount != null) { g.index.array.set(all); g.index.needsUpdate = true; g.setDrawRange(0, Infinity); U.s3dCount = null; }
          continue;
        }
        const keep = g.index.array, cov = c1 && c2 ? c1.map((x, i) => x | c2[i]) : c1 || c2, lies = hide ? liesOn(own, o, layer, from) : null;
        let k = 0;
        for (let t = 0; t < all.length; t += 3) {
          const a = all[t], b = all[t + 1], c = all[t + 2];
          if ((hide && hide[r[a]] && hide[r[b]] && hide[r[c]] && (!lies || (lies[a] && lies[b] && lies[c])) || cov && cov[a] && cov[b] && cov[c] || c3 && c3[a] && c3[b] && c3[c])
            && (!near || near(a, b, c))) continue;
          keep[k++] = a; keep[k++] = b; keep[k++] = c;
        }
        if (near) tuckOn(g, tucked(g, U, keep, k, near, c1 && c1.tuck || null));
        g.index.needsUpdate = true;
        g.setDrawRange(0, k);
        U.s3dCount = k;
        // viewer3d hides each mesh the masks leave under half of; here only a whole piece goes (pass 1): one part of a piece
        // taken away (a knee patch, a pocket of Jason's tactical trousers under boots) left a hole to the skin. What is left
        // of a part lies under the outer piece's depth (layers) and its cover
      }
      if (own.gone) gone.push(own.key);
    }
    return {gone};
  }

  // 2026-12-25 the corners of the skin still drawn that stand out of the cloth go in under it (opt.near(...).move), all points of one place together, beside what foot says of the foot in
  // its shoe. The same answer (the very object: tuckOn goes by it) as long as nothing changed
  function tucked(g, U, list, n, near, foot) {
    const key = `${n}|${near.at()}`, had = U.s3dIn; if (had && had.key === key && had.foot === foot && had.g === g) return had.t;
    const id = places(g), by = new Map();
    for (let t = 0; t < n; t++) { const m = near.move(list[t]); if (!m) continue; const w = id[list[t]], l = m[0] ** 2 + m[1] ** 2 + m[2] ** 2, x = by.get(w); if (!x || x.l < l) by.set(w, {m, l}); }
    let t = foot;
    if (by.size) {
      const mine = new Map(); if (foot) foot.at.forEach((i, k) => mine.set(i, [foot.by[k * 3], foot.by[k * 3 + 1], foot.by[k * 3 + 2]]));
      for (let i = 0; i < id.length; i++) { const x = by.get(id[i]); if (x && !mine.has(i)) mine.set(i, x.m); }
      t = {at: Uint32Array.from(mine.keys()), by: Float32Array.from([...mine.values()].flat())};
    }
    U.s3dIn = {key, foot, g, t};
    return t;
  }

  // ---- clothes over clothes (Save Garage 1.63.1 ui/wardrobe/viewer.js, changed): the vertices of a piece or of the body
  // that lie under the surface of a piece covering it (as the layer masks say who covers whom) are found in the files'
  // shared bind space: the nearest vertex of the outer piece within 3 cm, the inner one at most 2 cm under its surface or
  // anywhere above it, both surfaces facing the same way (not a lining facing the body), and not at the outer piece's edge
  // (a hem, a cuff, an open front). A triangle with all three covered isn't drawn (cull). See-through outer pieces never
  // hide. Changed here: the face and head (layer HEAD) are never covered (Save Garage marks them in its own body files;
  // ours have no such mark), and hair is left to hats().
  const COVER = Object.freeze({cell: 0.02, near: 0.03, side: 0.012, under: 0.02, facing: 0.5, over: 0.005});
  const HEAD = 'c31870ed', LOOSE = Object.freeze({cell: 0.06, near: 0.12, side: 0.06, under: 0.02, facing: 0.3, top: 0.03, low: 0.02});
  const coverCache = new Map();
  const ids = new WeakMap();
  let idNext = 0;
  const aid = a => { let x = ids.get(a); if (!x) ids.set(a, x = ++idNext); return x; };
  const hk = (x, y, z) => (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)) | 0;
  const seeThrough = m => [].concat(m.material || []).some(x => x && (x.transparent || x.alphaTest > 0 || x.opacity < 1));
  // a pause in a long job, so no task runs much over a frame. Not a timer: a page in the background gets its timers only once
  // a second (or a minute), and the job would stand still there
  const pause = (() => {
    if (typeof scheduler !== 'undefined' && scheduler && typeof scheduler.yield === 'function') return () => scheduler.yield();
    if (typeof MessageChannel === 'function') {
      const ch = new MessageChannel(), waiting = [];
      ch.port1.onmessage = () => { const r = waiting.shift(); if (r) r(); };
      return () => new Promise(r => { waiting.push(r); ch.port2.postMessage(0); });
    }
    return () => new Promise(r => setTimeout(r, 0));
  })();
  function shellOf(THREE, m, Rinv) {
    const g = m.geometry, mm = new THREE.Matrix4().multiplyMatrices(Rinv, m.matrixWorld), key = mm.elements.map(x => x.toFixed(5)).join(',');
    const at0 = g.getAttribute('position'), pos = home(at0);
    if (at0.s3dShell && at0.s3dShell.key === key) return at0.s3dShell;
    const nor = g.getAttribute('normal'), n = pos.count, P = new Float32Array(n * 3), N = new Float32Array(n * 3);
    const p = new THREE.Vector3(), q = new THREE.Vector3(), nm = new THREE.Matrix3().getNormalMatrix(mm);
    const weld = new Map(), id = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      p.fromBufferAttribute(pos, i).applyMatrix4(mm); P[i * 3] = p.x; P[i * 3 + 1] = p.y; P[i * 3 + 2] = p.z;
      if (nor) { q.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize(); N[i * 3] = q.x; N[i * 3 + 1] = q.y; N[i * 3 + 2] = q.z; }
      const k = `${Math.round(p.x * 1e4)},${Math.round(p.y * 1e4)},${Math.round(p.z * 1e4)}`;
      let w = weld.get(k); if (w == null) weld.set(k, w = weld.size); id[i] = w;
    }
    const all = m.userData.sgIndex || g.index.array, edges = new Map();
    for (let t = 0; t < all.length; t += 3) for (let e = 0; e < 3; e++) {
      const a = id[all[t + e]], b = id[all[t + (e + 1) % 3]], k = a < b ? a * 4194304 + b : b * 4194304 + a;
      edges.set(k, (edges.get(k) || 0) + 1);
    }
    const open = new Uint8Array(weld.size);
    for (const [k, c] of edges) if (c === 1) { open[Math.floor(k / 4194304)] = 1; open[k % 4194304] = 1; }
    const cells = new Map(), C = COVER.cell;
    for (let i = 0; i < n; i++) {
      const h = hk(Math.floor(P[i * 3] / C), Math.floor(P[i * 3 + 1] / C), Math.floor(P[i * 3 + 2] / C));
      let l = cells.get(h); if (!l) cells.set(h, l = []); l.push(i);
    }
    const edge = new Uint8Array(n);
    for (let i = 0; i < n; i++) edge[i] = open[id[i]];
    const loose = !!m.userData.s3dLoose, cellsL = loose ? new Map() : null;
    let ylo = Infinity, yhi = -Infinity;
    if (loose) for (let i = 0; i < n; i++) { const y = P[i * 3 + 1]; if (!edge[i]) { if (y < ylo) ylo = y; if (y > yhi) yhi = y; }
      const h = hk(Math.floor(P[i * 3] / LOOSE.cell), Math.floor(y / LOOSE.cell), Math.floor(P[i * 3 + 2] / LOOSE.cell)); let l = cellsL.get(h); if (!l) cellsL.set(h, l = []); l.push(i); }
    return (at0.s3dShell = {key, P, N, edge, cells, normals: !!nor, loose, cellsL, ylo, yhi});
  }
  const hit = {d: 0, x: 0, y: 0, z: 0};       // of the last covered(): how far out of the cloth (under it: below 0), and the cloth's normal there
  // rim: at the edge of the cloth too, what stands out of it right beside the edge (the foot in a closed shoe with a heel)
  function covered(S, x, y, z, nx, ny, nz, rim = false) {
    // 2026-12-23 loose: a stand-in model without masks (stage3d.js coverOnly), a little narrower than the body it is drawn on: the skin
    // up to 12 cm out of it counts as under it, between its waist and its hems (Jason's thighs came through Tactical Cargos (Earthy Green) in
    // big patches); only trousers: a top's sleeves end on the arm, and the skin beside them must stay
    if (S.loose && (y > S.yhi - LOOSE.top || y < S.ylo + LOOSE.low)) return 0;
    // 2026-12-23 (the owner: "we don't see any skin"): inside the trousers' own tube all skin goes: the cloth lies round the point on at least
    // three of four sides at its height (within 3 cm up or down, 18 cm out); below the hem, above the waist (2-3 cm rims) and beside a leg it stays
    if (S.loose) {
      const C = LOOSE.cell, cx = Math.floor(x / C), cy = Math.floor(y / C), cz = Math.floor(z / C); let side = 0;
      for (let i = -3; i <= 3; i++) for (let j = -1; j <= 1; j++) for (let k = -3; k <= 3; k++) {
        const l = S.cellsL.get(hk(cx + i, cy + j, cz + k));
        if (l) for (const v of l) { const dx = S.P[v * 3] - x, dy = S.P[v * 3 + 1] - y, dz = S.P[v * 3 + 2] - z; if (Math.abs(dy) > 0.03 || dx * dx + dz * dz > 0.0324) continue; side |= Math.abs(dx) > Math.abs(dz) ? (dx > 0 ? 1 : 2) : (dz > 0 ? 4 : 8); }
      }
      if (((side & 1) + (side >> 1 & 1) + (side >> 2 & 1) + (side >> 3 & 1)) >= 3) { hit.d = 0; hit.x = nx; hit.y = ny; hit.z = nz; return 1; }
    }
    const L = S.loose ? LOOSE : COVER, C = L.cell || COVER.cell, cx = Math.floor(x / C), cy = Math.floor(y / C), cz = Math.floor(z / C), r = S.loose ? 2 : 1, cells = S.loose ? S.cellsL : S.cells;
    let best = -1, d2 = L.near * L.near;
    for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) for (let k = -r; k <= r; k++) {
      const l = cells.get(hk(cx + i, cy + j, cz + k));
      if (l) for (const v of l) { const e = (S.P[v * 3] - x) ** 2 + (S.P[v * 3 + 1] - y) ** 2 + (S.P[v * 3 + 2] - z) ** 2; if (e < d2) { d2 = e; best = v; } }
    }
    if (best < 0 || (S.edge[best] && !S.loose && !rim) || !S.normals) return 0;   // (loose: its seams too, the y range above keeps the waist and the hems)
    const dx = x - S.P[best * 3], dy = y - S.P[best * 3 + 1], dz = z - S.P[best * 3 + 2];
    const d = dx * S.N[best * 3] + dy * S.N[best * 3 + 1] + dz * S.N[best * 3 + 2];
    if (nx * S.N[best * 3] + ny * S.N[best * 3 + 1] + nz * S.N[best * 3 + 2] < L.facing) return 0;
    if (d <= -L.under || d2 - d * d >= L.side * L.side) return 0;
    if (S.edge[best] && !S.loose && !(d > 0 && d2 - d * d < 6.4e-5)) return 0;   // (rim: within 8 mm)
    hit.d = d; hit.x = S.N[best * 3]; hit.y = S.N[best * 3 + 1]; hit.z = S.N[best * 3 + 2];
    return d > COVER.over ? 2 : 1;               // 2: it stands out of the cloth
  }
  // 2026-12-22: along a hem the skin goes on one triangle further under the cloth: a triangle beside open skin stays drawn. Without
  // it a line of the open body was seen under a short shirt, a skirt, at a boot's edge. marks: 1 or 2 per point the cloth covers (2:
  // it stands out of the cloth); a point marked 2 is let go only beside a wide piece of open skin (HEM triangles), not beside a
  // small spot in the middle of the cloth; one marked 3 never (a foot in a narrow shoe with a heel). shut(a, b, c): the cloth covers a triangle that has a point without a mark
  const HEM = 60;
  // a mesh's points as its file has them (tuckOn moves a few of the drawn ones)
  const home = pos => pos.s3dTuck ? pos.s3dTuck.home : pos;
  function places(g) {                          // the points that stand at one place (a seam of the picture), as one number
    const pos = g.getAttribute('position'), n = pos.count, from = home(pos);
    let id = pos.s3dPlaces;
    if (!id) {
      const at = new Map(); id = new Uint32Array(n);
      for (let i = 0; i < n; i++) {
        const k = `${Math.round(from.getX(i) * 1e4)},${Math.round(from.getY(i) * 1e4)},${Math.round(from.getZ(i) * 1e4)}`;
        let w = at.get(k); if (w == null) at.set(k, w = at.size);
        id[i] = w;
      }
      pos.s3dPlaces = id;
    }
    return id;
  }
  // the same for clothes under clothes: their triangles beside a hem of the outer piece stay drawn, and from there on the points it
  // covers go in under its surface (TUCK). A thick racing suit under a short-sleeved shirt began only below the sleeve, and the arm
  // looked cut; drawn where it is, the suit came out through the shirt. A point beside open cloth stays in its place: moved too, a
  // shoe's own lining came out at the trousers' hem. by: how far each point has to move (the mesh's own space).
  // Answers {at: points, by: x, y, z of each} or null; the marks of the triangles that stay are taken off
  const TUCK = 0.004;
  function tuck(g, all, marks, by) {
    const id = places(g), n = id.length, open = new Uint8Array(n), move = new Uint8Array(n), far = new Float32Array(n), best = new Int32Array(n).fill(-1);
    for (let t = 0; t < all.length; t += 3) {
      const a = all[t], b = all[t + 1], c = all[t + 2];
      if (!(marks[a] && marks[b] && marks[c])) open[id[a]] = open[id[b]] = open[id[c]] = 1;
    }
    for (let t = 0; t < all.length; t += 3) {
      const a = all[t], b = all[t + 1], c = all[t + 2];
      if (open[id[a]] || open[id[b]] || open[id[c]]) for (const i of [a, b, c]) if (marks[i] && !open[id[i]]) move[id[i]] = 1;
    }
    for (let i = 0; i < n; i++) if (marks[i] && move[id[i]]) {
      const l = by[i * 3] ** 2 + by[i * 3 + 1] ** 2 + by[i * 3 + 2] ** 2;
      if (l > far[id[i]]) { far[id[i]] = l; best[id[i]] = i; }
    }
    const at = [], to = [];
    for (let i = 0; i < n; i++) {
      const w = best[id[i]];
      if (w >= 0) { at.push(i); to.push(by[w * 3], by[w * 3 + 1], by[w * 3 + 2]); }
      if (marks[i] && open[id[i]]) marks[i] = 0;
    }
    return at.length ? {at: Uint32Array.from(at), by: Float32Array.from(to)} : null;
  }
  // 2026-12-23 the foot in a closed shoe with a heel (and a sock in any): its points that stand out of the shoe go in under it (the ball of the foot and the little toe
  // beside a narrow toe box, up to 1 cm). by: how far each point has to move (the mesh's own space, at rest). The points of one place go together,
  // and with their neighbours: a point the cloth gave no answer for, among moved ones, stood out as a spike
  function footIn(g, all, by) {
    const id = places(g), n = id.length, move = new Map(), at = [], to = [], len = m => m[0] ** 2 + m[1] ** 2 + m[2] ** 2;
    for (let i = 0; i < n; i++) { const m = [by[i * 3], by[i * 3 + 1], by[i * 3 + 2]], l = len(m), had = move.get(id[i]); if (l > 0 && !(had && len(had) >= l)) move.set(id[i], m); }
    if (!move.size) return null;
    for (let pass = 0; pass < 2; pass++) {
      const near = new Map();                    // place -> [x, y, z of the moves beside it, how many, how many of them move]
      for (let t = 0; t < all.length; t += 3) {
        const p = [id[all[t]], id[all[t + 1]], id[all[t + 2]]];
        if (!move.has(p[0]) && !move.has(p[1]) && !move.has(p[2])) continue;
        for (let j = 0; j < 3; j++) { let s = near.get(p[j]); if (!s) near.set(p[j], s = [0, 0, 0, 0, 0]); for (let k = 1; k < 3; k++) { const m = move.get(p[(j + k) % 3]); s[3]++; if (m) { s[0] += m[0]; s[1] += m[1]; s[2] += m[2]; s[4]++; } } }
      }
      for (const [w, s] of near) {
        const m = move.get(w);
        if (m) move.set(w, [0, 1, 2].map(c => (m[c] + s[c] / s[3]) / 2)); else if (s[4] >= s[3] * 0.6) move.set(w, [0, 1, 2].map(c => s[c] / s[4]));
      }
    }
    for (let i = 0; i < n; i++) { const m = move.get(id[i]); if (m) { at.push(i); to.push(m[0], m[1], m[2]); } }
    return {at: Uint32Array.from(at), by: Float32Array.from(to)};
  }
  // the tights on such a foot go where its skin goes (footIn): each point as the nearest point of the skin, at rest. Moved on their own, a net
  // with its large meshes was under the skin at the arch, and left where it was, it hung out beside the toe box
  function withFoot(THREE, m, lift, cov, skin, Rinv) {
    const t = skin && skin.userData.s3dCover && skin.userData.s3dCover.tuck;
    if (!t || !lift) return;
    const C = 0.012, cell = (x, y, z) => `${Math.floor(x / C)},${Math.floor(y / C)},${Math.floor(z / C)}`, p = new THREE.Vector3(), d = new THREE.Vector3(), near = new Map(), move = new Map();
    const A = new THREE.Matrix4().multiplyMatrices(Rinv, skin.matrixWorld), a3 = new THREE.Matrix3().setFromMatrix4(A), from = home(posOf(skin));
    t.at.forEach((i, k) => move.set(i, k));
    const low = new Float32Array(from.count * 3);
    for (let i = 0; i < from.count; i++) {
      p.fromBufferAttribute(from, i).applyMatrix4(A).toArray(low, i * 3);
      const c = cell(p.x, p.y, p.z), L = near.get(c); if (L) L.push(i); else near.set(c, [i]);
    }
    const B = new THREE.Matrix4().multiplyMatrices(Rinv, m.matrixWorld), back = new THREE.Matrix3().setFromMatrix4(B).invert(), pos = home(posOf(m)), own = new Map();
    if (cov.tuck) cov.tuck.at.forEach((i, k) => own.set(i, [cov.tuck.by[k * 3], cov.tuck.by[k * 3 + 1], cov.tuck.by[k * 3 + 2]]));
    for (let i = 0; i < pos.count; i++) if (lift.foot[i]) {
      p.fromBufferAttribute(pos, i).applyMatrix4(B);
      let best = -1, far = C * C;
      for (let x = -1; x < 2; x++) for (let y = -1; y < 2; y++) for (let z = -1; z < 2; z++) for (const j of near.get(cell(p.x + x * C, p.y + y * C, p.z + z * C)) || []) {
        const l = (low[j * 3] - p.x) ** 2 + (low[j * 3 + 1] - p.y) ** 2 + (low[j * 3 + 2] - p.z) ** 2;
        if (l < far) { far = l; best = j; }
      }
      const k = best < 0 ? undefined : move.get(best);
      if (k === undefined) own.delete(i); else own.set(i, d.fromArray(t.by, k * 3).applyMatrix3(a3).applyMatrix3(back).toArray());
    }
    cov.tuck = own.size ? {at: Uint32Array.from(own.keys()), by: Float32Array.from([...own.values()].flat())} : null;
  }
  // t: a tuck() answer or null. The points moved before go back first
  function tuckOn(g, t) {
    const pos = g.getAttribute('position'), was = pos.s3dTuck;
    if ((was ? was.now : null) === t) return;
    const T = was || (pos.s3dTuck = {home: pos.clone(), now: null}), H = T.home, by = k => (T.body ? T.body[k] : 0) + (T.shape ? T.shape[k] : 0);   // (the body sliders' move, body() below, and the body's own shape, shape())
    if (T.now) for (const i of T.now.at) pos.setXYZ(i, H.getX(i) + by(i * 3), H.getY(i) + by(i * 3 + 1), H.getZ(i) + by(i * 3 + 2));
    if (t) for (let k = 0; k < t.at.length; k++) { const i = t.at[k]; pos.setXYZ(i, H.getX(i) + t.by[k * 3] + by(i * 3), H.getY(i) + t.by[k * 3 + 1] + by(i * 3 + 1), H.getZ(i) + t.by[k * 3 + 2] + by(i * 3 + 2)); }
    T.now = t; pos.needsUpdate = true;
  }
  // 2026-12-22 the body sliders on the figure (ui/stage3d-body.js): a mesh's points moved by B (x, y, z a point, the mesh's own space; null: the
  // file's own place again) and its normals set to N (null: the file's own). The file's own positions and normals stay in home(), so the cover,
  // the hats and the tattoos keep working from the body at rest; a tuck (tuckOn) goes on top
  const plain = a => !a.isInterleavedBufferAttribute && a.itemSize === 3 && !a.normalized && a.array instanceof Float32Array && a.array.length === a.count * 3;
  function body(pos, B, nor, N) {
    if (pos && (B || (pos.s3dTuck && pos.s3dTuck.body))) {
      const T = pos.s3dTuck || (pos.s3dTuck = {home: pos.clone(), now: null}), H = T.home, S = T.shape || null; T.body = B || null;
      if (plain(pos) && plain(H)) { const a = pos.array, h = H.array; if (B) for (let i = 0; i < a.length; i++) a[i] = h[i] + B[i]; else a.set(h); if (S) for (let i = 0; i < a.length; i++) a[i] += S[i]; }   // (a slider drag: as quick as it can be)
      else for (let i = 0; i < pos.count; i++) pos.setXYZ(i, H.getX(i) + (B ? B[i * 3] : 0) + (S ? S[i * 3] : 0), H.getY(i) + (B ? B[i * 3 + 1] : 0) + (S ? S[i * 3 + 1] : 0), H.getZ(i) + (B ? B[i * 3 + 2] : 0) + (S ? S[i * 3 + 2] : 0));
      if (T.now) { const t = T.now; for (let k = 0; k < t.at.length; k++) { const i = t.at[k]; pos.setXYZ(i, pos.getX(i) + t.by[k * 3], pos.getY(i) + t.by[k * 3 + 1], pos.getZ(i) + t.by[k * 3 + 2]); } }
      pos.needsUpdate = true;
    }
    if (nor && (N || nor.s3dTuck)) {
      const U = nor.s3dTuck || (nor.s3dTuck = {home: nor.clone(), now: null}), H = U.home;
      if (plain(nor) && plain(H)) nor.array.set(N || H.array);
      else for (let i = 0; i < nor.count; i++) if (N) nor.setXYZ(i, N[i * 3], N[i * 3 + 1], N[i * 3 + 2]); else nor.setXYZ(i, H.getX(i), H.getY(i), H.getZ(i));
      nor.needsUpdate = true;
    }
  }
  // 2026-12-24 a piece that takes the body's own shape (ui/stage3d-more.js skin): its points moved by S for good; the file's own places stay in home(), and the
  // sliders' move and a tuck come on top of it
  function shape(pos, S) {
    const T = pos.s3dTuck || (pos.s3dTuck = {home: pos.clone(), now: null}), H = T.home; T.shape = S;
    for (let i = 0; i < pos.count; i++) pos.setXYZ(i, H.getX(i) + S[i * 3], H.getY(i) + S[i * 3 + 1], H.getZ(i) + S[i * 3 + 2]);
    pos.needsUpdate = true;
  }
  function hem(g, all, marks, shut = null) {
    const id = places(g), n = id.length;
    const mine = new Uint8Array(n), up = new Int32Array(n).fill(-1), size = new Uint32Array(n);
    let some = false;
    for (let i = 0; i < n; i++) if (marks[i]) { mine[id[i]] = 1; some = true; }
    if (!some) return;
    const top = x => { while (up[x] !== x) x = up[x] = up[up[x]]; return x; };
    for (let t = 0; t < all.length; t += 3) {   // the open triangles, and which of them hang together
      const a = all[t], b = all[t + 1], c = all[t + 2], x = id[a], y = id[b], z = id[c];
      if (marks[a] && marks[b] && marks[c] || shut && (mine[x] || mine[y] || mine[z]) && shut(a, b, c)) continue;
      for (const w of [x, y, z]) if (up[w] < 0) { up[w] = w; size[w] = 0; }
      const r = top(x);
      for (const w of [top(y), top(z)]) { const q = top(r); if (w !== q) { up[w] = q; size[q] += size[w]; } }
      size[top(x)]++;
    }
    for (let i = 0; i < n; i++) if (marks[i] && marks[i] !== 3 && up[id[i]] >= 0 && (marks[i] === 1 || size[top(id[i])] >= HEM)) marks[i] = 0;
  }
  // 2026-12-24 a small open spot in the middle of long trousers (the slit of a pocket: the skin stood in it, with hem()'s ring round it) is covered
  // like the rest: the game's own mask hides the skin there. named(a, b, c): the mask names this triangle; a spot has under SPOT triangles, all of
  // them named, and lies beside covered ones. What is wide open (the foot, the waist) stays as it is
  const SPOT = 40;
  function spots(g, all, marks, named) {
    const id = places(g), n = id.length, mine = new Uint8Array(n), up = new Int32Array(n).fill(-1), size = new Float64Array(n), beside = new Uint8Array(n);
    for (let i = 0; i < n; i++) if (marks[i]) mine[id[i]] = 1;
    const top = x => { while (up[x] !== x) x = up[x] = up[up[x]]; return x; };
    for (let t = 0; t < all.length; t += 3) {
      const p = [id[all[t]], id[all[t + 1]], id[all[t + 2]]], open = p.filter(w => !mine[w]);
      if (!open.length) continue;
      for (const w of open) if (up[w] < 0) up[w] = w;
      const r = top(open[0]);
      for (const w of open) { const q = top(w); if (q !== r) { up[q] = r; size[r] += size[q]; beside[r] |= beside[q]; } }
      size[r] += named(all[t], all[t + 1], all[t + 2]) ? 1 : 1e6;
      if (open.length < 3) beside[r] = 1;
    }
    let closed = 0;
    for (let i = 0; i < n; i++) if (!marks[i] && up[id[i]] >= 0) { const r = top(id[i]); if (beside[r] && size[r] < SPOT) { marks[i] = 1; closed++; } }
    return closed;
  }
  // run.alive(): false when a newer look came (the job stops). Answers true when what is covered changed
  // the inner meshes and, for each, the meshes over it and the cache key of that pair (cover and coverNow share it)
  function coverPlan(THREE, v) {
    const roots = new Set([...v.slots.values()].map(x => x.root));
    const under = (root, skipHair) => {
      const out = [];
      const walk = o => { if (o !== root && roots.has(o)) return; if (o.isMesh && o.geometry && o.geometry.index && !o.geometry.isInstancedBufferGeometry && !o.userData.s3dStandIn) out.push(o); for (const c of o.children) walk(c); };
      if (!skipHair) walk(root);
      return out;
    };
    const pieces = [...v.slots.values()].filter(x => !x.hidden && x.layer).map(x => ({layer: x.layer, rank: x.rank || 0, hides: [...(x.hides || []).filter(realMask).map(h => h[0]), ...(x.coverOnly || [])], meshes: under(x.root, x.hair)}));   // (2026-12-23 coverOnly: stage3d.js, a stand-in without masks)
    const inner = [...pieces.flatMap(pc => pc.meshes.map(m => ({m, layer: pc.layer, self: pc}))),
      ...under(v.base.root).map(m => ({m, layer: m.userData.sgLayer, self: null, body: true}))];
    for (const it of inner) {
      const o = overOf(it, pieces); it.outers = o.outers;
      it.key = it.outers.length ? pairKey(it, it.outers, o.soft, inner) : '';
    }
    return inner;
  }
  // the cover's cache: an inner mesh, the meshes over it (s: only by its kind, h: with a heel on this body) and, for tights in a closed shoe
  // with a heel, the feet in them
  const TIGHTS = '9583343f', SOCKS = 'fe838e0e', posOf = m => m.geometry.getAttribute('position');
  const footOf = inner => (inner.find(x => x.body && x.layer === LOWER) || {}).m || null;
  function pairKey(it, outers, soft, inner) {
    const foot = it.layer === TIGHTS && outers.some(m => m.userData.s3dShut) ? footOf(inner) : null;
    return `${aid(posOf(it.m))}|${it.body ? 'b' : ''}${foot ? 'f' + aid(posOf(foot)) : ''}|${outers.map(m => aid(posOf(m)) + (soft.has(m) ? 's' : '') + (m.userData.s3dHeel ? 'h' : '')).sort().join(',')}`;
  }
  // 2026-12-23 (FIGURE-1, inner clothes through outer ones at the slider ends: 301 points Lucia, 550 Jason): besides the pieces whose masks
  // name a layer, a piece of an outer kind (a jacket over a top, a top over trousers: rank, stage3d.js) covers the part of an inner piece
  // that lies right under it (within 2 cm, facing the same way: covered() 1), so the sliders cannot push it out; what stands out stays
  const OPT = {rank: false};   // OFF: measured 2026-12-23 on Lucia (4 outfits x 8 bodies): inner points out of an outer one 307 -> 286 only; kept for a later try (_opt)
  const overOf = (it, pieces) => {
    const outers = [], soft = new Set();
    if (!it.layer || (it.body && it.layer === HEAD)) return {outers, soft};
    for (const pc of pieces) {
      if (pc === it.self) continue;
      const named = pc.hides.includes(it.layer), ranked = !named && OPT.rank && !it.body && !!it.self && it.self.rank > 0 && pc.rank > it.self.rank;
      if (named || ranked) for (const m of pc.meshes) if (m.visible !== false && !seeThrough(m)) { outers.push(m); if (ranked) soft.add(m); }
    }
    return {outers, soft};
  };
  // 2026-12-16 review (must-fix): at once, before a picture is drawn: each mesh gets the cover of what is over it NOW where
  // that pair is cached, else none. Old marks of a piece taken off or hidden never cut holes while cover() works it out
  function coverNow(THREE, v) {
    if (!v.base || !v.base.root) return;
    for (const it of coverPlan(THREE, v)) it.m.userData.s3dCover = it.key && coverCache.get(it.key) || null;
  }
  async function cover(THREE, v, run = {}) {
    const alive = typeof run.alive === 'function' ? run.alive : () => true;
    if (!v.base || !v.base.root) return false;
    const roots = new Set([...v.slots.values()].map(x => x.root));
    const under = (root, skipHair) => {
      const out = [];
      const walk = o => { if (o !== root && roots.has(o)) return; if (o.isMesh && o.geometry && o.geometry.index && !o.geometry.isInstancedBufferGeometry && !o.userData.s3dStandIn) out.push(o); for (const c of o.children) walk(c); };
      if (!skipHair) walk(root);
      return out;
    };
    v.base.root.updateMatrixWorld(true);
    const Rinv = v.base.root.matrixWorld.clone().invert();
    const pieces = [...v.slots.values()].filter(x => !x.hidden && x.layer).map(x => ({layer: x.layer, rank: x.rank || 0, hides: [...(x.hides || []).filter(realMask).map(h => h[0]), ...(x.coverOnly || [])], meshes: under(x.root, x.hair)}));   // (2026-12-23 coverOnly: stage3d.js, a stand-in without masks)
    const inner = [...under(v.base.root).map(m => ({m, layer: m.userData.sgLayer, self: null, body: true})),      // (the body first: the tights go with its feet)
      ...pieces.flatMap(pc => pc.meshes.map(m => ({m, layer: pc.layer, self: pc})))];
    const p = new THREE.Vector3(), mm = new THREE.Matrix4(), nv = new THREE.Vector3(), lp = new THREE.Vector3(), ln = new THREE.Vector3(), AXIS = new THREE.Vector3(1, 0, 0);
    let changed = false, t0 = performance.now();
    const put = (m, c) => { if (m.userData.s3dCover !== c) { m.userData.s3dCover = c; changed = true; } };
    const breathe = async () => { if (performance.now() - t0 > 12) { await pause(); t0 = performance.now(); } return alive(); };
    for (const it of inner) {
      const {outers, soft} = overOf(it, pieces);
      if (!outers.length) { put(it.m, null); continue; }
      const g = it.m.geometry, key = pairKey(it, outers, soft, inner);
      let cov = coverCache.get(key);
      if (!cov) {
        const shells = [], softs = [];
        let lift = null;                          // (2026-12-23 a shoe with a heel: the foot, the tights, the trousers as they are in it)
        for (const m of outers) { shells.push(shellOf(THREE, m, Rinv)); softs.push(soft.has(m)); if (m.userData.s3dHeel) lift = lift || lifted(THREE, v, it.m, m.userData.s3dHeel); if (!(await breathe())) return false; }
        const pos = home(g.getAttribute('position')), nor = g.getAttribute('normal');
        if (!nor) { put(it.m, null); continue; }
        cov = new Uint8Array(pos.count);
        mm.multiplyMatrices(Rinv, it.m.matrixWorld);
        const nm = new THREE.Matrix3().getNormalMatrix(mm), shut = !!lift && outers.some(m => m.userData.s3dShut), sock = !!lift && it.layer === SOCKS,
          by = it.body && !shut ? null : new Float32Array(pos.count * 3), back = new THREE.Matrix3().setFromMatrix4(mm).invert();
        for (let i = 0; i < pos.count; i++) {
          let out = 0;
          p.fromBufferAttribute(pos, i).applyMatrix4(mm);
          nv.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize();
          const x = nv.x, y = nv.y, z = nv.z;
          if (lift) { lp.fromBufferAttribute(lift.pos, i).applyMatrix4(mm); if (lift.nor) ln.fromBufferAttribute(lift.nor, i).applyMatrix3(nm).normalize(); else ln.copy(nv); }
          for (let q = 0; q < shells.length; q++) {
            const S = shells[q], up = lift && outers[q].userData.s3dHeel, c = up ? covered(S, lp.x, lp.y, lp.z, ln.x, ln.y, ln.z, sock || it.body && !!outers[q].userData.s3dShut) : covered(S, p.x, p.y, p.z, x, y, z);
            if (softs[q]) { if (c === 1 && !cov[i]) cov[i] = 1; continue; }   // (an outer by its kind only: what lies under it goes, nothing is moved)
            if (c > cov[i]) cov[i] = c;
            if (c && by && (!it.body || up && outers[q].userData.s3dShut) && hit.d + TUCK > out) { out = hit.d + TUCK; nv.set(hit.x, hit.y, hit.z).multiplyScalar(-out); if (up) nv.applyAxisAngle(AXIS, -lift.turn[i]); nv.applyMatrix3(back).toArray(by, i * 3); }
            if (c === 2 && !by) break;
          }
          if ((i & 1023) === 1023 && !(await breathe())) return false;
        }
        const all = it.m.userData.sgIndex || g.index.array;
        if (it.body || sock) { hem(g, all, cov); cov.tuck = by && footIn(g, all, by); } else cov.tuck = tuck(g, all, cov, by);
        if (shut && it.layer === TIGHTS) withFoot(THREE, it.m, lift, cov, footOf(inner), Rinv);
        if (coverCache.size > 96) coverCache.delete(coverCache.keys().next().value);
        coverCache.set(key, cov);
      }
      put(it.m, cov);
    }
    return changed;
  }

  // ---- clothes over clothes, the depth (Save Garage 1.63.1 layering(), changed): each piece shown is drawn INSET further
  // from the camera for every layer of clothing over it (a piece covers another when it gives a mask for that one's
  // layer), at most INSET_MAX; the body one step under the deepest piece that covers its layer. Answers Map(material ->
  // metres); Save Garage moves the vertices in a shader, here the stage gives each material a depth offset.
  // 2.1.11: opt.flat(key) true: a small piece that sits on the skin (glasses, earrings, rings, a chain, a watch) is never put
  // deeper: 2 cm behind its place, a pair of glasses went behind the face and was not seen (a T-shirt's masks name their layer)
  const INSET = 0.006, INSET_MAX = 0.015;
  // 2026-12-24 which layer lies over which, from the inside out, as the masks of 2,900 clothes tell it (15793985, the T-shirts, names 64b4d967, the
  // trousers, 779 times and never the other way round). Only for a garment that names no mask itself (stage3d.js NO_MASK) and what is worn with it
  const ORDER = ['397a7c2f', 'e21b4d72', '2904db44', 'a9e764eb', '64b4d967', 'f272ee21', '07429d18', '15793985', '752a6eba', 'bbfa031c', '8dce12c6', '36ace485'];
  const seat = s => { const i = ORDER.indexOf(s.layer); return i >= 0 ? i : [-1, 4, 7, 5, 10][s.rank || 0]; };   // (no layer named: by its kind, stage3d.js CLOTH_RANK)
  const spans = new WeakMap();                  // a worn piece -> its lowest and highest point at rest (metres)
  function span(s) {
    if (spans.has(s)) return spans.get(s);
    let lo = Infinity, hi = -Infinity;
    s.root.traverse(o => { const at = o.isMesh && o.geometry && o.geometry.getAttribute('position'), P = at && home(at); if (P) for (let i = 0; i < P.count; i++) { const y = P.getY(i); if (y < lo) lo = y; if (y > hi) hi = y; } });
    const r = {lo, hi}; spans.set(s, r); return r;
  }
  function layers(v, opt = {}) {
    const step = opt.inset || INSET, most = opt.most || INSET_MAX, out = new Map(), flat = typeof opt.flat === 'function' ? opt.flat : () => false;
    const list = [];
    for (const [k, s] of v.slots) if (!s.hidden && (s.layer || s.noMask)) list.push({s, layer: s.layer, hides: (s.hides || []).filter(realMask).map(h => h[0]), up: 0, flat: s.layer !== SOCKS && s.layer !== TIGHTS && !!flat(k), seat: s.rank ? seat(s) : -1, skin: s.noMask || null});
    // 2026-12-24 skin: a garment without any mask (stage3d.js NO_MASK) lies over the skin of its kind; between it and another garment ORDER decides,
    // unless the other one's masks name it
    const covers = (a, layer) => !!layer && (a.hides.includes(layer) || !!a.skin && a.skin.includes(layer));
    // 2026-12-25 long trousers and shoes of which neither names the other (8 of 20 slim trousers name no shoe, 38 of 48 trousers do): 1 the trousers lie over the shoe, -1 a
    // boot of 20 cm and more over slim trousers (the boots up to the calf name them all), 0 they do not meet. A top puts the trousers 2 cm deeper, and the sock that
    // brogues, trainers and ankle boots bring along came out through the front of slim jeans
    const legs = (a, b) => {
      if (a.s.kind !== 'bottom' || b.s.kind !== 'feet' || covers(a, b.layer) || covers(b, a.layer)) return 0;
      const t = span(a.s), f = span(b.s);
      return t.lo - f.lo < 0.25 && f.hi > t.lo ? (f.hi - t.lo > 0.2 ? -1 : 1) : 0;
    };
    // 2026-12-25 a shoe lies over socks and tights, named by it or not (half of the shoes name no socks, as they have a sock of their own; socks are filed as an accessory, which flat() keeps in its place: the worn sock came through the shoe in patches)
    const over = (a, b) => covers(a, b.layer) || a.s.kind === 'feet' && (b.layer === SOCKS || b.layer === TIGHTS) || legs(a, b) > 0 || legs(b, a) < 0 || !!(a.skin || b.skin) && b.seat >= 0 && a.seat > b.seat && !b.hides.includes(a.layer);
    for (let n = 0; n < list.length; n++) {
      let moved = false;
      for (const a of list) for (const b of list) if (a !== b && !b.flat && over(a, b) && b.up < a.up + 1) { b.up = Math.min(a.up + 1, 3); moved = true; }
      if (!moved) break;
    }
    const set = (m, x) => { if (m && (!out.has(m) || out.get(m) < x)) out.set(m, x); };
    for (const x of list) if (x.up) x.s.root.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material || [])) set(m, Math.min(most, x.up * step)); });
    const roots = new Set([...v.slots.values()].map(s => s.root));
    const walk = o => {
      if (roots.has(o)) return;
      const layer = o.isMesh && o.userData.sgLayer;
      if (layer) {
        let up = -1;
        for (const x of list) if (covers(x, layer)) up = Math.max(up, x.up);
        if (up >= 0) for (const m of [].concat(o.material || [])) set(m, Math.min(most, (up + 1) * step));
      }
      for (const c of o.children) walk(c);
    };
    if (v.base && v.base.root) walk(v.base.root);
    return out;
  }

  // ---- hair under hats (fault A, 2026-12-11: strand hair came through every cap). 2.2.0, written anew (the owner, 2026-12-22: "her
  // hair, why is it missing", "even these small details ... someone wearing a hat", "like we don't see any skin"): until then a hat
  // took away every strand it touched, and with them the ponytail and the hair at the back of the head.
  // Nothing that could be seen is taken away any more. Seen from the middle of the head, in directions of one degree: how far out the skin
  // is, how far out the hat is. Hair stays press under the hat; where the hat ends it comes out from under the rim bit by bit (skirt),
  // never into the skin; the hole at the back of a cap is closed like the rest, so the hair shows in it and does not bulge out of it; the
  // opening of a mask or a hood at the face and the top of a visor are open. A ponytail (strands that go far out through the back of the
  // hat, gathered at one place) comes out as one through the hole of the cap, or from under its rim at the neck when it has none.
  // Hair that comes to the hat from outside (long hair beside a mask, a ponytail over the strap of a visor) and is over it stays over it.
  // A mask that is closed all around down to the neck has all the hair inside: none of it is drawn, nor what hangs down inside a hood.
  // A top counts as a hat when it has a crown over the head; then all of it behind the head counts (the hair is inside the top), and in
  // front only what is above hoodLow (hair that comes out of a hood lies on the chest). Mesh hair can't be pressed: what would come
  // through is hidden per vertex (s3dHat, cull()).
  // opt: {hats: [piece roots], hoods: [roots of tops that may have a hood], faces: [bandanas and neck gaiters: only a beard goes under
  // them, the hair lies on them (stage3d-hair.js)], beards: Set of the strands that are a beard, hair: [hair roots], centre: THREE.Vector3
  // in the body's space or null, lie: {push(p, low): p out of the neck and the clothes, front(x, y, z): over a top that is drawn nearer} or
  // null}. Answers how many points of the hair were moved, or hidden.
  // HAT, in metres: az x el: the directions; reach: farther out is no hat; skin: farther out is no head (the chest); inner: a surface
  // deeper in the head than this share of the skin is the inside of a mask; press, lie: under the hat, over the skin; flat, skirt: from the
  // rim on the hair is as flat as under it for so long (a strap is narrower than a piece of a strand), and rises over so long; over: this
  // far outside the hat when it comes to it, a strand lies over it; buckle: a strap with its knot is at most this thick, a tail hangs
  // over it; strands, long, gather, behind: a part of so many
  // strands, most of them so long, that all begin within this of one place (the second when there are over 1000) behind this, is a tail
  // or a bun; under: its tie lies so far under the hat; tiny, hole: an opening smaller than this (steradians) anywhere, or behind the
  // head, is closed; low: below this (the sine) is the neck; roof: a hat that covers less than this share of the top of the head is a
  // visor, a band or the straps of a mask: what is between them stays open, and a tail hangs over them; tight: a hood that lies closer
  // over the head than this has all the hair inside; side: a tail beside the middle by more than this is one of two; tail: it reaches this
  // far, or it is a bun; bend: what of it is turned down where it comes out at the neck
  const HAT = Object.freeze({az: 360, el: 180, poke: 30, reach: 0.3, skin: 0.16, inner: 0.8, press: 0.003, lie: 0.0015, flat: 0.008, skirt: 0.035, over: 0.035, buckle: 0.045, long: 0.08, tiny: 0.02, hole: 0.9, hoodUp: 0.4, hoodLow: -0.08, low: -0.35, strands: 20, gather: [0.0175, 0.024], behind: -0.045, under: 0.015, roof: 0.6, tight: 0.006, side: 0.03, tail: 0.12, bend: 0.14});
  const TURN = 2 * Math.PI, SKY = (() => {
    const o = {sa: new Float64Array(HAT.az), ca: new Float64Array(HAT.az), se: new Float64Array(HAT.el), ce: new Float64Array(HAT.el)};
    for (let a = 0; a < HAT.az; a++) { const t = (a + 0.5) / HAT.az * TURN - Math.PI; o.sa[a] = Math.sin(t); o.ca[a] = Math.cos(t); }
    for (let e = 0; e < HAT.el; e++) { const t = (e + 0.5) / HAT.el * Math.PI - Math.PI / 2; o.se[e] = Math.sin(t); o.ce[e] = Math.cos(t); }
    return o;
  })();
  // the direction (x, y, z), d long, as a number: rows of az from straight down to straight up
  function bin(x, y, z, d = 1) {
    const a = Math.min(HAT.az - 1, Math.floor((Math.atan2(x, z) + Math.PI) / TURN * HAT.az));
    return Math.min(HAT.el - 1, Math.max(0, Math.floor((Math.asin(Math.max(-1, Math.min(1, y / d))) + Math.PI / 2) / Math.PI * HAT.el))) * HAT.az + a;
  }
  // the triangles of the meshes near the head, nine numbers each, seen from its middle; keep(x, y, z) of a triangle's middle says if it counts
  function near(THREE, meshes, Rinv, c, keep) {
    const out = [], M = new THREE.Matrix4(), V = new THREE.Vector3();
    for (const o of meshes) {
      const g = o.geometry, at = g && g.getAttribute('position');
      if (!at || !g.index) continue;
      const pos = home(at), n = pos.count, P = new Float32Array(n * 3), all = o.userData.sgIndex || g.index.array, far = HAT.reach * HAT.reach;
      M.multiplyMatrices(Rinv, o.matrixWorld);
      for (let i = 0; i < n; i++) { V.fromBufferAttribute(pos, i).applyMatrix4(M); P[i * 3] = V.x - c.x; P[i * 3 + 1] = V.y - c.y; P[i * 3 + 2] = V.z - c.z; }
      for (let t = 0; t + 2 < all.length; t += 3) {
        const i = all[t] * 3, j = all[t + 1] * 3, k = all[t + 2] * 3, x = (P[i] + P[j] + P[k]) / 3, y = (P[i + 1] + P[j + 1] + P[k + 1]) / 3, z = (P[i + 2] + P[j + 2] + P[k + 2]) / 3;
        if (x * x + y * y + z * z > far || keep && !keep(x, y, z)) continue;
        out.push(P[i], P[i + 1], P[i + 2], P[j], P[j + 1], P[j + 2], P[k], P[k + 1], P[k + 2]);
      }
    }
    return out;
  }
  // hit(direction, how far out, facing out) for every direction each triangle covers
  function rays(T, hit) {
    const A = [0, 0, 0], X = new Float64Array(9), half = Math.PI / 2, up = HAT.el / Math.PI, round = HAT.az / TURN;
    for (let i = 0; i < T.length; i += 9) {
      const ax = T[i], ay = T[i + 1], az = T[i + 2], bx = T[i + 3], by = T[i + 4], bz = T[i + 5], cx = T[i + 6], cy = T[i + 7], cz = T[i + 8];
      const px = ay * bz - az * by, py = az * bx - ax * bz, pz = ax * by - ay * bx, qx = by * cz - bz * cy, qy = bz * cx - bx * cz, qz = bx * cy - by * cx, rx = cy * az - cz * ay, ry = cz * ax - cx * az, rz = cx * ay - cy * ax;
      const det = ax * qx + ay * qy + az * qz;
      if (Math.abs(det) < 1e-13) continue;                                // seen edge-on
      let lo = half, hi = -half;
      for (let k = 0; k < 3; k++) { const x = T[i + k * 3], y = T[i + k * 3 + 1], z = T[i + k * 3 + 2], e = Math.asin(Math.max(-1, Math.min(1, y / (Math.hypot(x, y, z) || 1)))); A[k] = Math.atan2(x, z); if (e < lo) lo = e; if (e > hi) hi = e; }
      // a side seen from the middle of the head is an arc: it may go higher or lower than both its ends
      X[0] = px; X[1] = py; X[2] = pz; X[3] = qx; X[4] = qy; X[5] = qz; X[6] = rx; X[7] = ry; X[8] = rz;
      for (let k = 0; k < 3; k++) {
        const nx = X[k * 3], ny = X[k * 3 + 1], nz = X[k * 3 + 2], n2 = nx * nx + ny * ny + nz * nz;
        if (!(n2 > 0)) continue;
        const f = i + k * 3, s = i + (k + 1) % 3 * 3, ux = -nx * ny, uy = n2 - ny * ny, uz = -nz * ny;
        const one = (T[f + 1] * uz - T[f + 2] * uy) * nx + (T[f + 2] * ux - T[f] * uz) * ny + (T[f] * uy - T[f + 1] * ux) * nz, two = (uy * T[s + 2] - uz * T[s + 1]) * nx + (uz * T[s] - ux * T[s + 2]) * ny + (ux * T[s + 1] - uy * T[s]) * nz;
        const most = Math.acos(Math.min(1, Math.abs(ny) / Math.sqrt(n2)));
        if (one > 0 && two > 0) hi = Math.max(hi, most); else if (one < 0 && two < 0) lo = Math.min(lo, -most);
      }
      A.sort((x, y) => x - y);
      const g0 = A[1] - A[0], g1 = A[2] - A[1], g2 = TURN - (A[2] - A[0]), gap = Math.max(g0, g1, g2);
      let from = gap === g0 ? A[1] : gap === g1 ? A[2] : A[0], span = TURN - gap;
      if (gap < Math.PI) { from = -Math.PI; span = TURN; if (ay + by + cy > 0) hi = half; else lo = -half; }     // straight up (or down) goes through it
      const e0 = Math.max(0, Math.ceil((lo + half) * up - 0.52)), e1 = Math.min(HAT.el - 1, Math.floor((hi + half) * up - 0.48));
      const a0 = Math.ceil((from + Math.PI) * round - 0.52), a1 = Math.min(a0 + HAT.az - 1, Math.floor((from + span + Math.PI) * round - 0.48));
      for (let e = e0; e <= e1; e++) for (let a = a0; a <= a1; a++) {
        const w = (a % HAT.az + HAT.az) % HAT.az, x = SKY.sa[w] * SKY.ce[e], y = SKY.se[e], z = SKY.ca[w] * SKY.ce[e];
        const s = x * px + y * py + z * pz, t = x * qx + y * qy + z * qz, u = x * rx + y * ry + z * rz, sum = s + t + u;
        if (sum === 0 || s / sum < -0.002 || t / sum < -0.002 || u / sum < -0.002) continue;
        const d = det / sum;
        if (d > 0.02 && d < HAT.reach) hit(e * HAT.az + w, d, sum > 0);
      }
    }
  }
  function bodyOf(v) {                          // the meshes of the body itself, without what is worn
    const worn = new Set([...v.slots.values()].map(s => s.root)), out = [];
    const walk = o => { if (worn.has(o)) return; if (o.isMesh && !o.userData.s3dStandIn && !o.isLineSegments2 && o.geometry) out.push(o); for (const x of o.children) walk(x); };
    walk(v.base.root);
    return out;
  }
  // the hat as the hair knows it: {at, top: how far out its inner and its outer side are (0: none there), on: 1 hat, 2 a hole that is
  // closed, 0 open, most: how far out the hair may be, skin, hole: the hole for a tail or null, shut: 1 where no hair can be seen, or
  // null, whole: a whole head of an animal (no hair can be seen anywhere), brim {r, y}: how far the hat reaches in each azimuth and how
  // high that is, roof: how much of the top of the head it covers}; null: no hat over the head
  function crown(THREE, v, hatRoots, hoodRoots, c, Rinv) {
    const N = HAT.az * HAT.el, base = v.base.root, body = bodyOf(v);
    const key = body.map(o => o.id).join(), had = base.userData.s3dHead;
    let skin = had && had.key === key ? had.skin : null;
    if (!skin) {
      skin = new Float32Array(N);
      rays(near(THREE, body, Rinv, c), (k, d, out) => { if (out && d < HAT.skin && d > skin[k]) skin[k] = d; });
      base.userData.s3dHead = {key, skin};
    }
    const at = new Float32Array(N), top = new Float32Array(N), sides = (inn, out) => (k, d) => { if (d > skin[k] * HAT.inner) { if (!inn[k] || d < inn[k]) inn[k] = d; if (d > out[k]) out[k] = d; } };
    let any = false, inside = null;                // inside: what lies in a top with its hood up
    const cloth = new Float32Array(N);             // the outer side of the other tops: hair lies on a collar, not inside it
    for (const r of hatRoots) { const T = near(THREE, meshesOf(r), Rinv, c); if (T.length) any = true; rays(T, sides(at, top)); }
    const lie = r => rays(near(THREE, meshesOf(r), Rinv, c), (k, d, out) => { if (out && d > skin[k] - 0.005 && d < (skin[k] || 0.14) + 0.07 && d > cloth[k]) cloth[k] = d; });
    for (const r of hoodRoots) {                  // up: over the head, from 50 degrees up
      const mine = new Float32Array(N), far = new Float32Array(N), T = near(THREE, meshesOf(r), Rinv, c, (x, y, z) => y > HAT.hoodLow || z < -0.01);
      if (!T.some((y, i) => i % 3 === 1 && y > 0.06)) { lie(r); continue; }
      rays(T, sides(mine, far));
      let all = 0, on = 0;
      for (let e = Math.round(HAT.el * 140 / 180); e < HAT.el; e++) for (let a = 0; a < HAT.az; a++) { all += SKY.ce[e]; if (mine[e * HAT.az + a] > 0) on += SKY.ce[e]; }
      if (on < all * HAT.hoodUp) { lie(r); continue; }
      any = true;
      inside ||= new Uint8Array(N);
      const gap = [];                              // a tight one (a hazmat suit's, half of it at most 6 mm over the skin; a hoodie's is 9): nothing hangs out of it
      for (let k = 0; k < N; k += 7) if (mine[k] > 0 && skin[k] && SKY.se[(k - k % HAT.az) / HAT.az] > HAT.low) gap.push(mine[k] - skin[k]);
      const tight = gap.sort((x, y) => x - y)[gap.length >> 1] < HAT.tight;
      if (tight) rays(near(THREE, meshesOf(r), Rinv, c, (x, y) => y > 1.8 * HAT.hoodLow), sides(mine, far));     // (the chin too: the beard)
      for (let k = 0; k < N; k++) if (mine[k] > 0) {
        if (!at[k] || mine[k] < at[k]) at[k] = mine[k];
        if (far[k] > top[k]) top[k] = far[k];
        const a = k % HAT.az, e = (k - a) / HAT.az;
        if (tight || SKY.se[e] < HAT.low && SKY.ca[a] < 0) inside[k] = 1;
      }
    }
    if (!any || !at.some(x => x > 0)) return null;
    let roof = 0, sky = 0;
    for (let e = Math.round(HAT.el * 5 / 6); e < HAT.el; e++) for (let a = 0; a < HAT.az; a++) { sky += SKY.ce[e]; if (at[e * HAT.az + a] > 0) roof += SKY.ce[e]; }
    roof /= sky;
    // a strap that lies inside the head (the end of a mask's loop) presses no hair; a tight ski mask lies as close and does
    // 2026-12-23 (lead, seen live: Dre'Quan's nose and lips through a bandana made for Jason's face): where the face is out through the mask and the
    // mask is all around that place, it goes in under it (pokes): poke = how far out the mask is there. A strap has nothing over or under it
    let poke = null;
    if (roof < HAT.roof) {
      const sunk = [];
      for (let k = 0; k < N; k++) if (top[k] && top[k] < skin[k] + HAT.lie) { sunk.push(k, top[k]); at[k] = top[k] = 0; }
      const seen = (k, da, de) => { const a = k % HAT.az, e = (k - a) / HAT.az; for (let i = 1; i <= HAT.poke; i++) { const f = e + de * i; if (f < 0 || f >= HAT.el) return false; if (at[f * HAT.az + (a + da * i + HAT.az) % HAT.az] > 0) return true; } return false; };
      for (let q = 0; q < sunk.length; q += 2) { const k = sunk[q]; if (seen(k, 1, 0) && seen(k, -1, 0) && seen(k, 0, 1) && seen(k, 0, -1)) (poke ||= new Float32Array(N))[k] = sunk[q + 1]; }
    } else {
      // a thin strap at the nape, well below the hat (a campaign hat's): the hair falls over it, so what is below the brim presses none.
      // end: where the hat ends in each azimuth (at the ears the strap begins at the brim: there it is where its neighbours end)
      const end = new Int16Array(HAT.az).fill(-1), is = (e, a) => at[e * HAT.az + a] > 0;
      let low = 0;
      for (let a = 0; a < HAT.az; a++) if (SKY.ca[a] < 0.35) {
        let e = HAT.el - 1;
        while (e >= 0 && !is(e, a)) e--;
        while (e >= 0 && is(e, a)) e--;
        end[a] = e;
        for (let open = 0, from = -1; e >= 0; e--) {
          if (is(e, a)) { if (from < 0) from = e; } else if (from < 0) open++; else { if (open >= 9 && from - e <= 14 && SKY.se[from] < -0.42) low++; from = -1; open = 1; }
        }
      }
      if (low > 20) for (let a = 0; a < HAT.az; a++) if (end[a] >= 0) {
        const l = [];
        for (let i = -12; i <= 12; i++) { const b = end[(a + i + HAT.az) % HAT.az]; if (b >= 0) l.push(b); }
        const m = l.sort((x, y) => x - y)[l.length >> 1];
        for (let e = end[a] < m - 4 ? m : end[a]; e >= 0; e--) at[e * HAT.az + a] = top[e * HAT.az + a] = 0;
      }
    }
    if (!at.some(x => x > 0)) return null;
    // the openings: what is not covered and hangs together
    const on = new Uint8Array(N), seen = new Uint8Array(N), stack = [], cell = TURN / HAT.az * Math.PI / HAT.el, step = Math.PI / HAT.el;
    for (let k = 0; k < N; k++) if (at[k] > 0) on[k] = 1;
    let hole = null;
    for (let k0 = 0; k0 < N; k0++) {
      if (on[k0] === 1 || seen[k0]) continue;
      const part = [], rim = new Set();
      let size = 0, x = 0, y = 0, z = 0, low = false, top = false;
      seen[k0] = 1; stack.push(k0);
      const go = k => { if (on[k] === 1) rim.add(k); else if (!seen[k]) { seen[k] = 1; stack.push(k); } };
      while (stack.length) {
        const k = stack.pop(), a = k % HAT.az, e = (k - a) / HAT.az, w = SKY.ce[e] * cell;
        part.push(k); size += w; x += w * SKY.sa[a] * SKY.ce[e]; y += w * SKY.se[e]; z += w * SKY.ca[a] * SKY.ce[e];
        go(e * HAT.az + (a + 1) % HAT.az); go(e * HAT.az + (a + HAT.az - 1) % HAT.az);
        if (e) go(k - HAT.az); else if (!low) { low = true; for (let i = 0; i < HAT.az; i++) go(i); }
        if (e < HAT.el - 1) go(k + HAT.az); else if (!top) { top = true; for (let i = 0; i < HAT.az; i++) go(e * HAT.az + i); }
      }
      const l = Math.hypot(x, y, z) || 1;
      if (!rim.size || !(size < HAT.tiny || roof > HAT.roof && !low && !top && size < HAT.hole && z / l < -0.25)) continue;
      const R = [...rim].map(k => { const a = k % HAT.az, e = (k - a) / HAT.az; return [SKY.sa[a] * SKY.ce[e], SKY.se[e], SKY.ca[a] * SKY.ce[e], at[k]]; });
      let sum = 0;
      for (const k of part) {
        const a = k % HAT.az, e = (k - a) / HAT.az, X = SKY.sa[a] * SKY.ce[e], Y = SKY.se[e], Z = SKY.ca[a] * SKY.ce[e];
        let w = 0, d = 0;
        for (const r of R) { const q = 1 / ((r[0] - X) ** 2 + (r[1] - Y) ** 2 + (r[2] - Z) ** 2); w += q; d += q * r[3]; }
        at[k] = d / w; on[k] = 2; sum += at[k];
      }
      if (size > 0.04 && z / l < -0.25 && (!hole || size > hole.size)) hole = {size, x: x / l, y: y / l, z: z / l, d: sum / part.length};
    }
    // how far every direction is from the nearest one that from() names (radians), and how far out the hat is there
    const spread = from => {
      const away = new Float32Array(N).fill(9), rim = new Float32Array(N);
      for (let k = 0; k < N; k++) if (from(k)) { away[k] = 0; rim[k] = at[k]; }
      for (let turn = 0; turn < 4; turn++) {
        const back = turn & 1, s = back ? 1 : -1;
        for (let i = 0; i < HAT.el; i++) {
          const e = back ? HAT.el - 1 - i : i, da = SKY.ce[e] * TURN / HAT.az, dd = Math.hypot(da, step), ee = e + s;
          for (let j = 0; j < HAT.az; j++) {
            const a = back ? HAT.az - 1 - j : j, k = e * HAT.az + a;
            if (!away[k]) continue;
            const q = e * HAT.az + (a + s + HAT.az) % HAT.az;
            if (away[q] + da < away[k]) { away[k] = away[q] + da; rim[k] = rim[q]; }
            if (ee < 0 || ee >= HAT.el) continue;
            for (let b = -1; b <= 1; b++) { const p = ee * HAT.az + (a + b + HAT.az) % HAT.az, d = away[p] + (b ? dd : step); if (d < away[k]) { away[k] = d; rim[k] = rim[p]; } }
          }
        }
      }
      return {away, rim};
    };
    const {away, rim} = spread(k => on[k]), most = new Float32Array(N);
    for (let k = 0; k < N; k++) {
      // tight on the skin: half way between the two; in the hole of a cap the hair shows, so there it keeps some height
      if (on[k]) { most[k] = on[k] === 2 ? Math.max(skin[k] + 0.006, at[k] + 0.002) : at[k] - Math.min(HAT.press, Math.max(0.0008, (at[k] - skin[k]) / 2)); continue; }
      const d = Math.max(0, away[k] * rim[k] - HAT.flat);
      most[k] = d < HAT.skirt ? Math.max(skin[k] + HAT.lie, rim[k] - HAT.press + 0.8 * d + d * d / 0.012, cloth[k] && cloth[k] + 0.004) : Infinity;
    }
    // under a wide brim the hair comes out from where the brim begins, in the same way as from under a rim: not at once as far as the
    // brim reaches (it came through it)
    for (let a = 0; a < HAT.az; a++) for (let e = HAT.el - 2, from = 0, d = -1; e >= 0; e--) {
      const k = e * HAT.az + a, up = k + HAT.az;
      if (d < 0) { if (on[k] === 2 || on[up] !== 1 || most[k] < most[up] + 0.004) continue; from = most[up]; d = 0; }
      d += step * from;
      const m = from + 0.8 * d + d * d / 0.012;
      if (d > HAT.skirt || m >= most[k]) d = -1; else most[k] = Math.max(skin[k] + HAT.lie, m);
    }
    // its brim: the farthest it reaches in every azimuth, and how high that is (the farthest of 10 degrees to each side)
    const brim = {r: new Float32Array(HAT.az), y: new Float32Array(HAT.az)}, r0 = new Float32Array(HAT.az), y0 = new Float32Array(HAT.az);
    for (let k = 0; k < N; k++) if (on[k] === 1) { const a = k % HAT.az, e = (k - a) / HAT.az, r = top[k] * SKY.ce[e]; if (r > r0[a]) { r0[a] = r; y0[a] = top[k] * SKY.se[e]; } }
    for (let a = 0; a < HAT.az; a++) for (let i = -10; i <= 10; i++) { const b = (a + i + HAT.az) % HAT.az; if (r0[b] > brim.r[a]) { brim.r[a] = r0[b]; brim.y[a] = y0[b]; } }
    // closed all around, over the head and at the neck: everything under it is out of sight, but for the edge of a hole. Or a whole
    // animal's head over the face and the nape whose neck piece lies open on the shoulders (a helmet reaches less far down)
    const share = (low, high, side = 0, wide = 180) => {
      let n = 0, all = 0;
      for (let e = Math.round((low + 90) * HAT.el / 180); e < Math.round((high + 90) * HAT.el / 180); e++) for (let i = -wide; i < wide; i++, all++) if (on[e * HAT.az + Math.round((side + i + 360) % 360 * HAT.az / 360)]) n++;
      return n / all;
    };
    let shut = inside;
    const neck = share(60, 90) > 0.9 ? share(-72, -50) : 0, whole = neck <= 0.9 && neck > 0.44 && share(-42, -30, 0, 100) > 0.95 && share(-20, 30, 180, 50) > 0.9;
    if (neck > 0.9 || whole) {
      const edge = hole ? spread(k => on[k] === 2).away : null;
      shut ||= new Uint8Array(N);
      for (let k = 0; k < N; k++) if (on[k] === 1 && !(edge && edge[k] * at[k] < 0.015)) shut[k] = 1;
    }
    return {at, top, on, most, skin, hole, shut, whole, brim, roof, poke};
  }
  // what of the head itself comes out through a hat (the ears through a ski mask) goes in under its outer side; H null: back to its place
  function pokes(THREE, v, H, c, Rinv) {
    const M = new THREE.Matrix4(), p = new THREE.Vector3(), turn = new THREE.Matrix3();
    for (const o of bodyOf(v)) {
      const g = o.geometry, pos = g.getAttribute('position'), from = home(pos), at = [], by = [];
      if (H) {
        M.multiplyMatrices(Rinv, o.matrixWorld);
        turn.setFromMatrix4(M).invert();
        for (let i = 0; i < pos.count; i++) {
          p.fromBufferAttribute(from, i).applyMatrix4(M).sub(c);
          const d = p.length();
          if (!(d > 0.02) || d > HAT.skin) continue;
          const k = bin(p.x, p.y, p.z, d), t = H.on[k] === 1 ? H.top[k] : H.poke ? H.poke[k] : 0;
          if (!t || d < t - 0.001 || d > t + 0.03) continue;
          p.multiplyScalar((t - 0.002) / d - 1).applyMatrix3(turn);
          at.push(i); by.push(p.x, p.y, p.z);
        }
      }
      if (at.length || pos.s3dTuck) tuckOn(g, at.length ? {at: Uint32Array.from(at), by: Float32Array.from(by)} : null);
    }
  }
  // how much of the step in front of a jacket (3.5 cm) a point of the hair may take under the hat's brim (k: its direction, r: how far it is
  // from the head's middle line, y: its height): not more than it is below the brim, or it would show through a visor
  const beside = (H, k, r, y) => { const a = k % HAT.az; return Math.min(1, Math.max(0, (H.brim.y[a] - y) / 0.035, (r - H.brim.r[a]) / 0.01)); };
  function hats(THREE, v, opt = {}) {
    const hatRoots = (opt.hats || []).filter(Boolean), hoodRoots = (opt.hoods || []).filter(Boolean), hairRoots = (opt.hair || []).filter(Boolean);
    if (!v.base || !v.base.root) return 0;
    v.base.root.updateMatrixWorld(true);
    const Rinv = v.base.root.matrixWorld.clone().invert(), c = opt.centre, lines = [], meshes = [];
    // what is not shown (the own hair while another hairstyle is on) has no part in it: its ponytail would decide where the tie is
    const walk = o => { if (o.visible === false || o.userData.sgHidden === true) return; if (o.isLineSegments2 && o.geometry.getAttribute('instanceStart')) lines.push(o); else if (o.isMesh && o.geometry && o.geometry.index && !o.geometry.isInstancedBufferGeometry) meshes.push(o); for (const x of o.children) walk(x); };
    for (const r of hairRoots) walk(r);
    const over = (opt.faces || []).filter(Boolean), beards = opt.beards || new Set();
    const hat = c && (hatRoots.length || hoodRoots.length) ? crown(THREE, v, hatRoots, hoodRoots, c, Rinv) : null;
    const mask = c && over.length ? crown(THREE, v, [...hatRoots, ...over], hoodRoots, c, Rinv) : hat;    // what the face and a beard are under
    pokes(THREE, v, mask, c, Rinv);
    const p = new THREE.Vector3(), mm = new THREE.Matrix4(), plans = [];
    let moved = 0;
    for (const l of lines) {
      const g = l.geometry, a = g.getAttribute('instanceStart'), data = a.data, U = l.userData, H = beards.has(l) ? mask : hat;
      if (!U.s3dPos || U.s3dPos.length !== data.array.length) {
        U.s3dPos = data.array.slice();
        const ca = g.getAttribute('instanceColorStart');
        U.s3dCol = ca ? ca.data.array.slice() : null;
        U.s3dMore = null;
      }
      // (what stage3d-hair.js knows of each piece: how it sways and how wide it is; how far it is drawn in front of a jacket)
      const more = ['s3dLoose', 's3dAhead'].map(n => g.getAttribute(n)).filter(Boolean), kept = U.s3dMore || (U.s3dMore = more.map(a => a.array.slice()));
      const ca = g.getAttribute('instanceColorStart'), src = U.s3dPos, col = U.s3dCol, stride = data.stride, segs = src.length / stride;
      if (!H) {                                   // no hat: every strand again
        if (U.s3dKept != null) { data.array.set(src); data.needsUpdate = true; if (ca && col) { ca.data.array.set(col); ca.data.needsUpdate = true; } more.forEach((a, i) => { a.array.set(kept[i]); a.needsUpdate = true; }); g.instanceCount = Infinity; U.s3dKept = U.cosGeo = null; }   // (cosGeo: stage3d-cosmetics.js takes its copy of a beard from here again)
        continue;
      }
      const to = new THREE.Matrix4().multiplyMatrices(Rinv, l.matrixWorld), so = a.offset, eo = g.getAttribute('instanceEnd').offset;
      // its strands: pieces in a row, each starting where the one before ended; starts: where each begins, and the end
      const starts = [0];
      for (let q = 1; q < segs; q++) if (src[q * stride + so] !== src[(q - 1) * stride + eo] || src[q * stride + so + 1] !== src[(q - 1) * stride + eo + 1] || src[q * stride + so + 2] !== src[(q - 1) * stride + eo + 2]) starts.push(q);
      starts.push(segs);
      plans.push({name: l.name || '', g, so, eo, data, U, H, ca, src, col, stride, segs, more, kept, to, back: to.clone().invert(), starts, hid: new Uint8Array(segs), front: new Float32Array(segs * 2).fill(1), at: null, tie: null, over: null, move: null, free: false});   // hid: a piece that is out of sight, front: how much of s3dAhead each end may keep
    }
    // a ponytail or a bun, and what the hat does with it: over (its tie is in the open, or this is a visor, a band, the straps of a
    // mask), or it comes out at the back (move)
    for (const x of hat && !hat.shut ? plans : []) {
      const T = x.H === hat && !/beard/i.test(x.name) ? tieOf(x, c, p) : null;
      if (!T) continue;
      if (hat.roof < HAT.roof) x.over = swing(x, hat, T, c, p); else if (hat.on[bin(T.x, T.y, T.z)]) {
        x.move = tailTo(THREE, hat, T);
        x.through = !!hat.hole && Math.abs(T.x) <= HAT.side;
        if (x.move && !x.through && opt.lie) { x.droop = droop(x, T, p); if (x.droop) { x.droop.by = x.move; x.move = null; } }
      } else x.free = true;
      x.tie = T;
    }
    const X = [], Y = [], Z = [], D = [], K = [], state = [];
    for (const plan of plans) {
      if (plan.droop) { moved += hang(plan, hat, c, p, opt.lie); continue; }
      if (plan.move) continue;
      const {src, stride, so, eo, H, starts, segs, back, over: S, free} = plan, at = plan.at = new Float32Array(segs * 6);    // each piece's start and end as they go under the hat
      for (let q = 0; q + 1 < starts.length; q++) {
        const s0 = starts[q], n = starts[q + 1] - s0;
        for (let i = 0; i <= n; i++) {
          const o = i < n ? (s0 + i) * stride + so : (s0 + n - 1) * stride + eo;
          p.set(src[o], src[o + 1], src[o + 2]).applyMatrix4(plan.to);
          const x = X[i] = p.x - c.x, y = Y[i] = p.y - c.y, z = Z[i] = p.z - c.z, d = D[i] = Math.hypot(x, y, z) || 1e-6;
          K[i] = bin(x, y, z, d);
        }
        // where each point is: 0 on the head, under the hat; 1 in the open; 2 over the hat. From the open it is decided where the hat
        // begins, not at the skirt around it
        let now = H.most[K[0]] === Infinity ? 1 : 0, open = 0, run = 0;
        for (let i = 0; i <= n; i++) {
          const k = K[i], on = H.on[k];
          if (S) now = 2;
          else if (free) now = on === 1 ? 0 : 1;        // (a low tail beside a hat: only a brim over it matters)
          else if (H.most[k] === Infinity) { now = 1; open = i + 1; } else if (now === 1 && on) {
            now = D[i] > (on === 1 ? H.top[k] : H.most[k]) + HAT.over || Z[i] > 0 && Y[i] < HAT.low * D[i] ? 2 : 0;
            state.fill(now, open, i);
          }
          state[i] = now;
        }
        let gone = false, was = false, off = 1;     // off: how much of the step in front of a jacket it may take, from the rim of the hat on
        for (let i = 0; i <= n; i++) {
          const k = K[i], d = D[i], o = i < n ? (s0 + i) * stride + so : (s0 + n - 1) * stride + eo;
          let u = !state[i] && d > H.most[k] ? H.most[k] / d : 1, side = 0;
          const l = i ? Math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1], Z[i] - Z[i - 1]) : 0;
          run += l;
          off = !state[i] && H.on[k] === 1 ? -0.5 : Math.min(1, off + l / 0.02);
          if (S) {                                 // the same way out for all of the tail at this height, from the tie on
            const b = Math.max(0, Math.min(S.by.length - 1, (Y[i] - S.y0) / S.step)), e = Math.floor(b), f = Math.min(1, run / 0.025);
            side = (S.by[e] + ((S.by[e + 1] ?? S.by[e]) - S.by[e]) * (b - e)) * f * f * (3 - 2 * f);
          }
          const ahead = off > 0 ? off * beside(H, k, Math.hypot(X[i], Z[i]), Y[i]) : 0;
          if (u !== 1 || side) { p.set(c.x + X[i] * u + side * (S ? S.x : 0), c.y + Y[i] * u, c.z + Z[i] * u + side * (S ? S.z : 0)).applyMatrix4(back); moved++; } else p.set(src[o], src[o + 1], src[o + 2]);
          if (i < n) { const e = (s0 + i) * 6; at[e] = p.x; at[e + 1] = p.y; at[e + 2] = p.z; plan.front[(s0 + i) * 2] = ahead; }
          if (i) { const e = (s0 + i) * 6 - 3; at[e] = p.x; at[e + 1] = p.y; at[e + 2] = p.z; plan.front[(s0 + i) * 2 - 1] = ahead; }
          if (H.whole || H.shut && !state[i] && H.shut[k]) gone = true;     // in a closed mask, and so is the rest of it
          if (i && gone && was) plan.hid[s0 + i - 1] = 1;
          was = gone;
        }
      }
    }
    // a point of the tail in its new place; when it does not go through a hole of the hat it comes out from under the rim, so there it stays under it
    const put = (dst, i, src, j, d, M, back, through) => {
      dst[i] = src[j] + d.x; dst[i + 1] = src[j + 1] + d.y; dst[i + 2] = src[j + 2] + d.z;
      if (through) return;
      p.set(dst[i], dst[i + 1], dst[i + 2]).applyMatrix4(M).sub(c);
      const far = p.length() || 1e-6, most = hat.most[bin(p.x, p.y, p.z, far)];
      if (far <= most) return;
      p.multiplyScalar(most / far).add(c).applyMatrix4(back);
      dst[i] = p.x; dst[i + 1] = p.y; dst[i + 2] = p.z;
    };
    for (const {g, so, eo, data, U, ca, src, col, stride, segs, more, kept, hid, front, at, back, to, move, through, ahead} of plans) {
      const dst = data.array, cd = ca && col ? ca.data.array : null, cs = ca ? ca.data.stride : 0, d = move && move.clone().applyMatrix3(new THREE.Matrix3().setFromMatrix4(back));
      let k = 0;
      for (let s = 0; s < segs; s++) {
        if (hid[s]) continue;
        // from the kept copy: an earlier hat left other strands here
        const o = s * stride, x = k * stride + so, y = k * stride + eo;
        if (d) { put(dst, x, src, o + so, d, to, back, through); put(dst, y, src, o + eo, d, to, back, through); }
        else for (let e = 0; e < 3; e++) { dst[x + e] = at[s * 6 + e]; dst[y + e] = at[s * 6 + 3 + e]; }
        if (cd) cd.set(col.subarray(s * cs, s * cs + cs), k * cs);
        more.forEach((a, i) => { const w = a.itemSize; for (let e = 0; e < w; e++) a.array[k * w + e] = w === 2 && ahead ? ahead[s * 2 + e] : kept[i][s * w + e] * (w === 2 ? front[s * 2 + e] : 1); });   // (what is under the hat is never drawn in front)
        k++;
      }
      data.needsUpdate = true;
      if (cd) ca.data.needsUpdate = true;
      for (const a of more) a.needsUpdate = true;
      g.instanceCount = k;
      U.s3dKept = k; U.cosGeo = null;
    }
    for (const m of meshes) {
      const H = hat;
      if (!H) { if (m.userData.s3dHat) m.userData.s3dHat = null; continue; }
      const pos = m.geometry.getAttribute('position'), cov = new Uint8Array(pos.count);
      mm.multiplyMatrices(Rinv, m.matrixWorld);
      for (let i = 0; i < pos.count; i++) { p.fromBufferAttribute(pos, i).applyMatrix4(mm).sub(c); const d = p.length() || 1e-6, k = bin(p.x, p.y, p.z, d); if (H.on[k] && d > H.most[k] || H.shut && H.shut[k]) { cov[i] = 1; moved++; } }
      m.userData.s3dHat = cov;
    }
    return moved;
  }
  // a ponytail, a bun: in the files each is a part of its own whose strands all begin at one place behind the crown (so in 42 of
  // Lucia's 107 hairstyles; the roots of loose hair are all over the head). Answers that place from the head's middle, or null
  function tieOf({src, stride, so, starts, segs, eo, to}, c, p) {
    const n = starts.length - 1;
    if (n < HAT.strands) return null;
    let x = 0, y = 0, z = 0, sq = 0, long = 0;
    for (let q = 0; q < n; q++) {
      const o = starts[q] * stride + so;
      p.set(src[o], src[o + 1], src[o + 2]).applyMatrix4(to).sub(c);
      x += p.x; y += p.y; z += p.z; sq += p.lengthSq();
      let l = 0;
      for (let k = starts[q]; k < starts[q + 1]; k++) l += Math.hypot(src[k * stride + eo] - src[k * stride + so], src[k * stride + eo + 1] - src[k * stride + so + 1], src[k * stride + eo + 2] - src[k * stride + so + 2]);
      if (l > HAT.long) long++;
    }
    const wide = Math.sqrt(Math.max(0, (sq - (x * x + y * y + z * z) / n) / n));
    return wide <= HAT.gather[n > 1000 ? 1 : 0] && z / n < HAT.behind && long >= n * 0.4 ? {x: x / n, y: y / n, z: z / n, wide, n} : null;
  }
  // a tail that hangs over straps: how far it goes out for them, one number for each height (by, from y0 up in steps), away from the head
  // (x, z), so the strands stay in their order; up to the tie it grows quickly, below a strap the tail falls back slowly
  function swing({src, stride, so, segs, to}, H, T, c, p) {
    const step = 0.005, y0 = -0.4, by = new Float32Array(120), l = Math.hypot(T.x, T.z) || 1, x = T.x / l, z = T.z / l;
    for (let s = 0; s < segs; s++) {
      p.set(src[s * stride + so], src[s * stride + so + 1], src[s * stride + so + 2]).applyMatrix4(to).sub(c);
      const d = p.length() || 1e-6, k = bin(p.x, p.y, p.z, d), t = H.top[k] + 0.003, cos = (p.x * x + p.z * z) / d, b = Math.floor((p.y - y0) / step);
      if (H.on[k] !== 1 || d > t || d < H.at[k] - 0.03 || H.top[k] > H.at[k] + HAT.buckle || cos < 0.5 || b < 0 || b >= by.length) continue;
      by[b] = Math.max(by[b], Math.min(0.045, (t - d) / cos));
    }
    for (let b = by.length - 2; b >= 0; b--) by[b] = Math.max(by[b], by[b + 1] - 0.12 * step);
    for (let b = 1; b < by.length; b++) by[b] = Math.max(by[b], by[b - 1] - 0.7 * step);
    return {x, z, y0, step, by};
  }
  // a tail that comes out at the neck, from under the rim, hangs down there: from its tie on it is turned down, less and less over the
  // first HAT.bend, so the rest of it hangs as before. null: a bun (it ends near its tie). Answers {x, z: the way out, turn: how far, radians}
  function droop({src, stride, so, eo, starts, to}, T, p) {
    const n = starts.length - 1, l = Math.hypot(T.x, T.z) || 1, x = T.x / l, z = T.z / l;
    let out = 0, up = 0, far = 0, m = 0;
    for (let q = 0; q < n; q += 1 + (n >> 9)) {
      const o = starts[q] * stride + so;
      p.set(src[o], src[o + 1], src[o + 2]).applyMatrix4(to);
      const x0 = p.x, y0 = p.y, z0 = p.z;
      let run = 0, ax = x0, ay = y0, az = z0, done = false;
      for (let k = starts[q]; k < starts[q + 1]; k++) {
        p.set(src[k * stride + eo], src[k * stride + eo + 1], src[k * stride + eo + 2]).applyMatrix4(to);
        run += Math.hypot(p.x - ax, p.y - ay, p.z - az); ax = p.x; ay = p.y; az = p.z;
        if (!done && run > 0.06) { out += (ax - x0) * x + (az - z0) * z; up += ay - y0; done = true; }
      }
      far += Math.hypot(ax - x0, ay - y0, az - z0); m++;
    }
    return m && far / m > HAT.tail ? {x, z, turn: Math.max(0, Math.min(1.7, Math.atan2(up, Math.max(1e-6, out)) + 1.1))} : null;
  }
  // each strand of it again from its tie, piece after piece, over the neck and the clothes (lie) and under the brim
  function hang(plan, H, c, p, lie) {
    const {src, stride, so, eo, to, back, starts, segs, droop: B} = plan, at = plan.at = new Float32Array(segs * 6), ahead = plan.ahead = new Float32Array(segs * 2);
    let moved = 0;
    for (let q = 0; q + 1 < starts.length; q++) {
      const s0 = starts[q], n = starts[q + 1] - s0, low = 0.002 + 0.007 * (q * 0.618034 % 1);
      let x = 0, y = 0, z = 0, ax = 0, ay = 0, az = 0, run = 0;
      for (let i = 0; i <= n; i++) {
        const o = i < n ? (s0 + i) * stride + so : (s0 + n - 1) * stride + eo;
        p.set(src[o], src[o + 1], src[o + 2]).applyMatrix4(to);
        const px = p.x, py = p.y, pz = p.z;
        if (!i) { x = px + B.by.x; y = py + B.by.y; z = pz + B.by.z; } else {
          const dx = px - ax, dy = py - ay, dz = pz - az;
          run += Math.hypot(dx, dy, dz);
          const f = Math.min(1, run / HAT.bend), a = B.turn * (1 - f * f * (3 - 2 * f)), C = Math.cos(a), S = Math.sin(a), out = dx * B.x + dz * B.z, w = dz * B.x - dx * B.z, o2 = out * C + dy * S;
          x += o2 * B.x - w * B.z; y += dy * C - out * S; z += o2 * B.z + w * B.x;
        }
        ax = px; ay = py; az = pz;
        p.set(x, y, z);
        lie.push(p, low);
        p.sub(c);
        const d = p.length() || 1e-6, k = bin(p.x, p.y, p.z, d), front = Math.min(1, run / 0.02) * beside(H, k, Math.hypot(p.x, p.z), p.y);
        if (d > H.most[k]) p.multiplyScalar(H.most[k] / d);
        p.add(c); x = p.x; y = p.y; z = p.z;
        const over = front > 0 && lie.front(x, y, z) ? front : 0;
        p.applyMatrix4(back);
        if (i < n) { const e = (s0 + i) * 6; at[e] = p.x; at[e + 1] = p.y; at[e + 2] = p.z; ahead[(s0 + i) * 2] = over; }
        if (i) { const e = (s0 + i) * 6 - 3; at[e] = p.x; at[e + 1] = p.y; at[e + 2] = p.z; ahead[(s0 + i) * 2 - 1] = over; }
        moved++;
      }
    }
    return moved;
  }
  // how far a tail moves to come out at the back of the hat; null: there is no way out. Its tie (t) lies under the hat (HAT.under), so
  // no cut ends are seen: in the hole of a cap, or above the rim at the neck
  function tailTo(THREE, H, {x, y, z}) {
    const to = (X, Y, Z, d) => new THREE.Vector3(X * d - x, Y * d - y, Z * d - z), side = Math.abs(x) > HAT.side;
    if (H.hole && !side) { const {hole} = H, k = bin(hole.x, hole.y, hole.z); return to(hole.x, hole.y, hole.z, Math.max(H.skin[k] + 0.004, hole.d - HAT.under)); }
    const mid = side ? Math.round((Math.atan2(x, z) + Math.PI) / TURN * HAT.az) : 0;      // (the azimuths begin behind the head: bin())
    let low = 0, n = 0;                            // the rim there
    for (let a = mid - 16; a < mid + 16; a++) for (let e = Math.floor(HAT.el * 0.15); e < HAT.el; e++) if (H.on[e * HAT.az + (a + HAT.az * 2) % HAT.az]) { low += e; n++; break; }
    if (n < 16) return null;
    const el = (low / n) / HAT.el * Math.PI - Math.PI / 2 + HAT.under / 0.1, l = Math.hypot(x, z) || 1;
    if (el < -1.2) return null;
    const Y = Math.sin(el), X = side ? x / l * Math.cos(el) : 0, Z = (side ? z / l : -1) * Math.cos(el), k = bin(X, Y, Z);
    return to(X, Y, Z, Math.min(H.most[k], H.skin[k] + 0.02));
  }
  // the middle of the head in the body's space: the head bone, a little up and forward (where the skull's middle is)
  function headCentre(THREE, v) {
    const b = v.base && v.base.bones && v.base.bones.get('SKEL_Head');
    if (!b) return null;
    v.base.root.updateMatrixWorld(true);
    const p = b.getWorldPosition(new THREE.Vector3()).applyMatrix4(v.base.root.matrixWorld.clone().invert());
    return p.add(new THREE.Vector3(0, HEAD_UP, HEAD_FWD));
  }
  const HEAD_UP = 0.07, HEAD_FWD = 0.015;

  // ---- shoes with a heel (2026-12-23, the user: "I see all the high heels have a problem": the foot lay flat over the shoe, the strap hung
  // beside the ankle). The body's file has flat feet. A shoe with a heel is made for a raised foot and stands right as it is, its sole 4 to 12 cm
  // lower. Each shoe says itself which foot it is made for: its file has a helper bone at the ball of the raised foot (MH_L_HiToe or MH_L_MidToe;
  // a flat shoe has MH_L_Toe at the body's own toe joint). The line from the ankle to that bone against the line from the ankle to the toe joint
  // is how far the foot goes down: 39.8 degrees in 20 of Lucia's models, 24.2 in 2 (112 models measured, the other 90 are flat). The toes bend
  // back, so that they lie on the inner sole, the foot goes a little forward and up, and the back of the heel in and down (its own bone,
  // MH_L_HeelFoot: turned with the foot only, it stood 13 mm out of every heel cup). HEEL: measured on the inner soles and heel cups of 16 models.
  // Only the bones that carry the foot's skin turn (BM_: bare feet, tights, socks, nails and tattoos hang on them), never SKEL_L_Foot: the shoe
  // hangs on that one, and with it turned (tried 2026-12-16) shoe and foot came apart
  const RAISED = /^MH_([LR])_(?:Hi|Mid)Toe$/, HEEL = Object.freeze({least: 0.14, most: 1.05, toes: 0.7, up: 0.0058, fwd: 0.0216, heel: [-0.36, -0.0246, 0.0288]});   // (radians; metres a radian)
  const FEET = /^(?:BM_[LR]_(?:Foot|Toe|ToeCrease|AnkleCounter)|MH_[LR]_HeelFoot)$/;       // the bones stand() turns; what hangs on them goes with them
  const bonesOf = root => { const out = new Set(); root.traverse(o => { if (o.isSkinnedMesh && o.skeleton) for (const b of o.skeleton.bones) out.add(b); }); return out; };
  const high = root => { if (root.userData.s3dHeelIs) return true; for (const b of bonesOf(root)) if (RAISED.test(b.name)) return true; return false; };
  // a bone's place at rest in the body's space, whatever the pose is (a piece's own bones too)
  function restAt(THREE, base, b) {
    const M = new THREE.Matrix4(), L = new THREE.Matrix4();
    for (let o = b; o && o !== base.root; o = o.parent) {
      const r = base.bones.get(o.name) === o ? base.rest.get(o.name) : o.userData.sgRest;
      M.premultiply(r ? L.compose(r[0], r[1], r[2]) : L.compose(o.position, o.quaternion, o.scale));
    }
    return M;
  }
  // how far the foot goes down in this shoe (radians), 0: a flat one. A raised shoe gets its own unturned copies of the foot bones it hangs on
  // (the two ankle boots with a middle heel do): it stays as it is while the foot turns
  function raised(THREE, v, root) {
    const U = root.userData, base = v.base;
    if (!base || !base.bones) return 0;
    if (U.s3dHeel != null && U.s3dHeelOf === base.root) return U.s3dHeel;
    let a = 0;
    const at = b => new THREE.Vector3().setFromMatrixPosition(restAt(THREE, base, b));
    for (const b of bonesOf(root)) {
      const side = RAISED.exec(b.name), foot = side && base.bones.get(`BM_${side[1]}_Foot`), toe = side && base.bones.get(`BM_${side[1]}_Toe`);
      if (!foot || !toe) continue;
      const A = at(foot), down = p => Math.atan2(A.y - p.y, p.z - A.z);
      a = Math.max(a, down(at(b)) - down(at(toe)));
    }
    if (!a && U.s3dHeelIs) a = U.s3dHeelIs;           // (2026-12-24 a shape of the big list: ui/stage3d-more.js heelOf)
    if (!(a > HEEL.least && a < HEEL.most)) a = 0;
    if (a) apart(THREE, base, root);
    root.traverse(o => { if (o.isMesh) o.userData.s3dHeel = a; });
    U.s3dHeelOf = base.root;
    return (U.s3dHeel = a);
  }
  function apart(THREE, base, root) {
    const mine = new Map(), own = root.userData.sgGrafted || (root.userData.sgGrafted = []);
    const turns = b => { for (let o = b; o && o !== base.root; o = o.parent) if (FEET.test(o.name)) return true; return false; };
    const copy = b => {
      if (!turns(b)) return b;
      if (mine.has(b)) return mine.get(b);
      const r = (base.bones.get(b.name) === b ? base.rest.get(b.name) : b.userData.sgRest) || [b.position, b.quaternion, b.scale], c = new THREE.Bone();
      c.name = 'shoe:' + b.name;                 // (another name: viewer3d's poseGrafted turns a piece's own bones by their names)
      c.position.copy(r[0]); c.quaternion.copy(r[1]); c.scale.copy(r[2]);
      c.userData.sgRest = [c.position.clone(), c.quaternion.clone(), c.scale.clone()];
      mine.set(b, c); copy(b.parent).add(c); own.push(c);
      return c;
    };
    root.traverse(o => {
      if (!o.isSkinnedMesh) return;
      const was = o.skeleton.bones, now = was.map(copy);
      if (now.some((b, i) => b !== was[i])) o.bind(new THREE.Skeleton(now, o.skeleton.boneInverses.map(m => m.clone())), o.bindMatrix);
    });
  }
  // where the foot's bones go in shoes raised by a (radians): Map(name -> the move, in the body's space at rest)
  function footMoves(THREE, base, a) {
    const out = new Map(), at = n => { const b = base.bones.get(n); return b ? new THREE.Vector3().setFromMatrixPosition(restAt(THREE, base, b)) : null; };
    const about = (p, by, to) => new THREE.Matrix4().makeTranslation(to.x, to.y, to.z).multiply(new THREE.Matrix4().makeRotationX(by)).multiply(new THREE.Matrix4().makeTranslation(-p.x, -p.y, -p.z));
    const back = a * HEEL.toes, d = new THREE.Vector3(0, HEEL.up * a, HEEL.fwd * a);
    for (const s of ['L', 'R']) {
      const A = at(`BM_${s}_Foot`), T = at(`BM_${s}_Toe`), C = at(`BM_${s}_ToeCrease`), H = at(`MH_${s}_HeelFoot`);
      if (!A || !T) continue;
      const M = about(A, a, A.clone().add(d));
      out.set(`BM_${s}_Foot`, M);
      out.set(`BM_${s}_Toe`, about(T, a - back, T.clone().applyMatrix4(M)));
      if (C) out.set(`BM_${s}_ToeCrease`, about(C, a - back / 2, C.clone().applyMatrix4(M)));
      if (H) out.set(`MH_${s}_HeelFoot`, about(H, a * (1 + HEEL.heel[0]), H.clone().applyMatrix4(M).add(new THREE.Vector3(0, HEEL.heel[1] * a, HEEL.heel[2] * a))));
      out.set(`BM_${s}_AnkleCounter`, about(A, a / 2, A.clone().addScaledVector(d, 0.5)));
    }
    return out;
  }
  // by name: a piece that came while the feet were turned has copies of these bones under the same names (viewer3d bindToBase), which turn alike
  const moveOf = (moves, base, b) => { for (let o = b; o && o !== base.root; o = o.parent) if (moves.has(o.name)) return moves.get(o.name); return null; };
  // the pose's bones with the feet standing in shoes raised by a: bones {name: {t, r, s}} as viewer3d setPose takes them
  function stand(THREE, v, a, bones) {
    const base = v.base, out = Object.assign({}, bones), moves = a ? footMoves(THREE, base, a) : new Map();
    for (const [n, M] of moves) {
      const b = base.bones.get(n), r = base.rest.get(n);
      if (!b || !r) continue;
      const P = restAt(THREE, base, b.parent), up = moveOf(moves, base, b.parent), D = P.clone().invert();
      if (up) D.multiply(up.clone().invert());
      D.multiply(M).multiply(P);                 // the move as the bone's parent sees it
      const t = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(), had = out[n] || {};
      D.decompose(t, q, s);
      const t0 = Array.isArray(had.t) ? new THREE.Vector3().fromArray(had.t) : r[0].clone(), q0 = Array.isArray(had.r) ? new THREE.Quaternion().fromArray(had.r) : r[1].clone();
      out[n] = Object.assign({}, had, {t: t0.applyQuaternion(q).add(t).toArray(), r: q.multiply(q0).normalize().toArray()});
    }
    return out;
  }
  // a mesh's points and normals at rest, but with the feet in shoes raised by a (0: flat ones): {pos, nor, foot: 1 for each point of the foot, 2 of the toes, turn:
  // how far each point is turned about the x axis}. The cover (what of the skin, the tights, the
  // trousers lies under the shoe) is worked out from these. null: nothing of the mesh is at the feet
  function lifted(THREE, v, m, a) {
    const g = m.geometry, base = v.base, pos = home(g.getAttribute('position')), nor = g.getAttribute('normal'), si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight');
    if (!base || !m.isSkinnedMesh || !si || !sw) return null;
    const had = pos.s3dLift; if (had && had.a === a && had.of === base.root) return had.r;
    const moves = footMoves(THREE, base, a), of = m.skeleton.bones.map(b => moveOf(moves, base, b));
    let r = null;
    if (of.some(Boolean)) {
      const mm = new THREE.Matrix4().multiplyMatrices(base.root.matrixWorld.clone().invert(), m.matrixWorld), back = mm.clone().invert(), n = pos.count, P = new Float32Array(n * 3), N = nor ? new Float32Array(n * 3) : null, foot = new Uint8Array(n), turn = new Float32Array(n);
      const mine = of.map(M => M && back.clone().multiply(M).multiply(mm)), by = of.map(M => M ? Math.atan2(M.elements[6], M.elements[5]) : 0), toe = m.skeleton.bones.map(b => /_Toe\d*$/.test(b.name)), p = new THREE.Vector3(), q = new THREE.Vector3(), sum = new THREE.Vector3();
      for (let i = 0; i < n; i++) {
        let w = 0; for (let k = 0; k < 4; k++) if (mine[si.getComponent(i, k)]) w += sw.getComponent(i, k);
        if (w > 0.5) { let t = 0; for (let k = 0; k < 4; k++) if (toe[si.getComponent(i, k)]) t += sw.getComponent(i, k); foot[i] = t > 0.5 ? 2 : 1; }
        if (w > 0) for (let k = 0; k < 4; k++) turn[i] += by[si.getComponent(i, k)] * sw.getComponent(i, k);
        p.fromBufferAttribute(pos, i);
        if (w > 0) { sum.copy(p).multiplyScalar(1 - w); for (let k = 0; k < 4; k++) { const M = mine[si.getComponent(i, k)], x = M ? sw.getComponent(i, k) : 0; if (x) sum.addScaledVector(q.copy(p).applyMatrix4(M), x); } sum.toArray(P, i * 3); }
        else p.toArray(P, i * 3);
        if (!N) continue;
        p.fromBufferAttribute(nor, i);
        if (w > 0) { sum.copy(p).multiplyScalar(1 - w); for (let k = 0; k < 4; k++) { const M = mine[si.getComponent(i, k)], x = M ? sw.getComponent(i, k) : 0; if (x) sum.addScaledVector(q.copy(p).transformDirection(M), x); } sum.normalize().toArray(N, i * 3); }
        else p.toArray(N, i * 3);
      }
      r = {pos: new THREE.BufferAttribute(P, 3), nor: N && new THREE.BufferAttribute(N, 3), foot, turn};
    }
    pos.s3dLift = {a, of: base.root, r};
    return r;
  }
  // 2026-12-25 (the owner: in Ankle Strap Stilettos 92d3d2bd the foot stands in the shoe, the fishnet's foot beside it: toes behind the strap, the inner
  // sole empty): stand() turns the bones that carry the foot's skin (FEET), but the feet of tights and socks hang on others (the fishnet: 21 of its
  // points on BM_L_Foot, the rest on the ankle and the leg), so they stayed flat. Each point of a tights' or socks' foot now hangs on the same bones
  // as the skin under it (the nearest point of the body's foot, as the file has both at rest): it goes where the foot goes, in any shoe, pose and
  // body shape. Once per mesh and body (both sources: Save Garage's files and the list's). Bones the piece lacks are added to its skeleton, at
  // rest where the body has them. Answers how many points were tied anew
  const SNUG_FOOT = Object.freeze({near: 0.025, cell: 0.02, off: 0.0006}), footSkins = new WeakMap(), footDone = new WeakMap();
  function feet(THREE, v) {
    const base = v.base;
    if (!base || !base.root || !base.bones) return 0;
    const pieces = [...v.slots.values()].filter(s => !s.hidden && s.root && (s.layer === TIGHTS || s.layer === SOCKS));
    if (!pieces.length) return 0;
    base.root.updateMatrixWorld(true);
    const Rinv = base.root.matrixWorld.clone().invert(), turn = b => { for (let o = b; o && o !== base.root; o = o.parent) if (FEET.test(o.name)) return true; return false; };
    // the body's foot: its points at rest and their four bones (base bones) and weights, in cells
    let skin = footSkins.get(base.root);
    if (!skin) {
      const P = [], N = [], J = [], W = [], G = [], K = [], q = new THREE.Vector3(), grid = new Map(), p = new THREE.Vector3(), cellOf = (x, y, z) => Math.floor(x / SNUG_FOOT.cell) + ',' + Math.floor(y / SNUG_FOOT.cell) + ',' + Math.floor(z / SNUG_FOOT.cell);
      const roots = new Set([...v.slots.values()].map(s => s.root));
      const walk = o => { if (roots.has(o) || (o.isMesh && o.userData.s3dStandIn)) return;
        if (o.isSkinnedMesh && o.userData.sgLayer === LOWER && o.geometry.getAttribute('skinIndex')) {
          const g = o.geometry, pos = home(g.getAttribute('position')), nor = home(g.getAttribute('normal')), si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight'), mm = new THREE.Matrix4().multiplyMatrices(Rinv, o.matrixWorld), nm = new THREE.Matrix3().getNormalMatrix(mm), reg = regions(g);
          for (let i = 0; i < pos.count; i++) {
            let f = 0; for (let k = 0; k < 4; k++) if (sw.getComponent(i, k) > 0 && turn(o.skeleton.bones[si.getComponent(i, k)])) f += sw.getComponent(i, k);
            if (!(f > 0)) continue;
            p.fromBufferAttribute(pos, i).applyMatrix4(mm);
            const n = P.length / 3; P.push(p.x, p.y, p.z); G.push(reg ? reg[i] : 0); K.push(Math.min(1, f)); q.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize(); N.push(q.x, q.y, q.z);
            for (let k = 0; k < 4; k++) { const b = o.skeleton.bones[si.getComponent(i, k)], w = sw.getComponent(i, k); J.push(w > 0 && b ? base.bones.get(b.name) || null : null); W.push(w > 0 && b && base.bones.get(b.name) ? w : 0); }
            const c = cellOf(p.x, p.y, p.z); if (!grid.has(c)) grid.set(c, []); grid.get(c).push(n);
          }
        }
        for (const c of o.children) walk(c); };
      walk(base.root);
      footSkins.set(base.root, skin = {P, N, J, W, G, K, grid});         // (K: the foot bones' share of a point)
    }
    if (!skin.P.length) return 0;
    const {P, N, J, W, G, K, grid} = skin, p = new THREE.Vector3();
    let tied = 0;
    for (const s of pieces) s.root.traverse(o => {
      if (!o.isSkinnedMesh || !o.skeleton || footDone.get(o) === base.root) return;
      footDone.set(o, base.root);
      const g = o.geometry, pos = home(g.getAttribute('position'));
      let si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight');
      if (!si || !sw) return;
      const bones = o.skeleton.bones.slice(), inv = o.skeleton.boneInverses.map(m => m.clone()), at = new Map(bones.map((b, k) => [b, k]));
      // a bone of the body the piece has (itself, else its own copy of one, at rest where its file has it: Save Garage's socks 12510f45 have only
      // copies): the others' rest is worked out against it (the piece's bind against the body at rest)
      let ref = bones.findIndex(b => base.bones.get(b.name) === b);
      if (ref < 0) ref = bones.findIndex(b => base.bones.has(b.name) && b.userData && b.userData.sgRest);
      if (ref < 0) return;
      const Rref = restAt(THREE, base, bones[ref]);
      const index = b => { if (at.has(b)) return at.get(b); const k = bones.length; bones.push(b); inv.push(restAt(THREE, base, b).invert().multiply(Rref).multiply(inv[ref])); at.set(b, k); return k; };
      const mm = new THREE.Matrix4().multiplyMatrices(Rinv, o.matrixWorld), I = [], Wn = [], who = [], T = g.getAttribute('position').s3dTuck, S = T && T.shape;   // (S: the body's own shape on the file's places: what is drawn)
      for (let i = 0; i < pos.count; i++) {
        p.fromBufferAttribute(pos, i); if (S) { p.x += S[i * 3]; p.y += S[i * 3 + 1]; p.z += S[i * 3 + 2]; } p.applyMatrix4(mm);
        const cx = Math.floor(p.x / SNUG_FOOT.cell), cy = Math.floor(p.y / SNUG_FOOT.cell), cz = Math.floor(p.z / SNUG_FOOT.cell);
        let best = -1, d0 = SNUG_FOOT.near * SNUG_FOOT.near;
        for (let x = cx - 1; x <= cx + 1; x++) for (let y = cy - 1; y <= cy + 1; y++) for (let z = cz - 1; z <= cz + 1; z++) {
          const c = grid.get(x + ',' + y + ',' + z); if (!c) continue;
          for (const n of c) { const d = (P[n * 3] - p.x) ** 2 + (P[n * 3 + 1] - p.y) ** 2 + (P[n * 3 + 2] - p.z) ** 2; if (d < d0) { d0 = d; best = n; } }
        }
        if (best >= 0) who.push(i, best);
      }
      if (!who.length) return;
      // its own geometry, its own bones' numbers: the file's geometry is shared with the kept copy of the piece (viewer3d openKept), which must stay as
      // the file has it; the points, normals and triangles stay shared (the sliders, the tuck and the cull work on them as before)
      const g2 = new THREE.BufferGeometry();
      for (const [k, a] of Object.entries(g.attributes)) g2.setAttribute(k, a);
      for (const [k, a] of Object.entries(g.morphAttributes)) g2.morphAttributes[k] = a;
      g2.morphTargetsRelative = g.morphTargetsRelative; g2.setIndex(g.index); for (const x of g.groups) g2.addGroup(x.start, x.count, x.materialIndex);
      g2.drawRange = g.drawRange; g2.boundingBox = g.boundingBox; g2.boundingSphere = g.boundingSphere; g2.userData = Object.assign({}, g.userData, {s3dReg: null}); g2.name = g.name;
      g2.setAttribute('skinIndex', si = new THREE.BufferAttribute(new Uint16Array(si.count * 4).map((x, i) => si.getComponent(i >> 2, i & 3)), 4));
      g2.setAttribute('skinWeight', sw = new THREE.BufferAttribute(new Float32Array(sw.count * 4).map((x, i) => sw.getComponent(i >> 2, i & 3)), 4));
      // the body's region numbers on those points (COLOR_1, as the skin and Save Garage's tights have them): the shoe's masks take the tights' foot
      // where they take the skin's (the net stood over the inner sole where the skin under it was gone); the leg keeps none (0: never a mask's)
      const own = regions(g), R = new Float32Array(pos.count * 4);
      if (own) for (let i = 0; i < pos.count; i++) R[i * 4] = own[i] / 255;
      g2.setAttribute('color_1', new THREE.BufferAttribute(R, 4));
      // and its own points: the foot's lie on the skin, SNUG_FOOT.off over it along the skin's normal (the fishnet's foot stood 1.5 to 7.6 mm off it, and
      // where a shoe's inner side lies that close to the foot, the net came out over the shoe); a point only goes nearer or out, never sideways. Tights
      // come nearer bit by bit from the ankle down; a sock keeps its own thickness (the inside of its rim lay over the outside: a frayed edge)
      const P2 = new Float32Array(pos.count * 3), back = mm.clone().invert();
      for (let i = 0; i < pos.count; i++) { P2[i * 3] = pos.getX(i); P2[i * 3 + 1] = pos.getY(i); P2[i * 3 + 2] = pos.getZ(i); }
      for (let q = 0; q < who.length; q += 2) {
        const i = who[q], n = who[q + 1];
        p.fromBufferAttribute(pos, i); if (S) { p.x += S[i * 3]; p.y += S[i * 3 + 1]; p.z += S[i * 3 + 2]; } p.applyMatrix4(mm);
        const nx = N[n * 3], ny = N[n * 3 + 1], nz = N[n * 3 + 2], d = (p.x - P[n * 3]) * nx + (p.y - P[n * 3 + 1]) * ny + (p.z - P[n * 3 + 2]) * nz, k = Math.min(1, K[n] * 2), by = d < SNUG_FOOT.off ? SNUG_FOOT.off - d : s.layer === SOCKS ? 0 : (SNUG_FOOT.off - d) * k * k * (3 - 2 * k);
        p.x += nx * by; p.y += ny * by; p.z += nz * by; p.applyMatrix4(back); if (S) { p.x -= S[i * 3]; p.y -= S[i * 3 + 1]; p.z -= S[i * 3 + 2]; } p.toArray(P2, i * 3);
      }
      const pos2 = new THREE.BufferAttribute(P2, 3);
      g2.setAttribute('position', pos2);
      if (T && T.shape) shape(pos2, T.shape);                // (what was on the file's places before stays on: the body's own shape, the sliders)
      if (T && T.body) body(pos2, T.body, null, null);
      o.geometry = g2;
      for (let q = 0; q < who.length; q += 2) {
        const i = who[q], n = who[q + 1]; let sum = 0;
        for (let k = 0; k < 4; k++) { const b = J[n * 4 + k], w = W[n * 4 + k]; I[k] = b && w > 0 ? index(b) : 0; Wn[k] = b && w > 0 ? w : 0; sum += Wn[k]; }
        if (!(sum > 0)) continue;
        for (let k = 0; k < 4; k++) { si.setComponent(i, k, I[k]); sw.setComponent(i, k, Wn[k] / sum); }
        if (G[n]) R[i * 4] = G[n] / 255;
        tied++;
      }
      if (bones.length !== o.skeleton.bones.length) o.bind(new THREE.Skeleton(bones, inv), o.bindMatrix);
      const at0 = g.getAttribute('position'); if (at0.s3dLift) at0.s3dLift = null;   // (lifted() again with the new bones)
    });
    return tied;
  }
  // 2026-12-25 (the owner's stilettos over a fishnet and leggings: the toes and the inner side of the foot were missing). layers() draws a piece deeper for
  // every piece over it, and always the whole of it: the leg's skin under tights, leggings and a shoe 6 cm, so the sole of an open shoe stood before
  // the toes. Over the foot itself there are only the shoe and what is in it: there the skin goes most.skin deep at most (as with a bare leg: 2 cm),
  // tights and socks most.over. A point's share of the foot is what its foot bones carry of it (s3dFoot), so it changes softly at the ankle; the
  // rest is given back in the shader. The stage sets how much: footUp(material) {u: the uniform, most}
  const footUps = new WeakMap();
  function footDepth(THREE, v, most = {skin: 0.02, over: 0.017}) {
    const base = v.base;
    if (!base || !base.root) return 0;
    const roots = new Set([...v.slots.values()].map(s => s.root)), turn = b => { for (let o = b; o && o !== base.root; o = o.parent) if (FEET.test(o.name)) return true; return false; };
    let n = 0;
    const one = (o, deep) => {
      const g = o.geometry, si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight');
      if (!si || !sw || !o.skeleton) return;
      if (!g.getAttribute('s3dFoot') || g.userData.s3dFootOf !== si) {
        const T = o.skeleton.bones.map(b => turn(b)), F = new Float32Array(si.count); let some = false;
        for (let i = 0; i < si.count; i++) { let f = 0; for (let k = 0; k < 4; k++) if (T[si.getComponent(i, k)]) f += sw.getComponent(i, k); if (f > 0) { F[i] = Math.min(1, f); some = true; } }
        g.setAttribute('s3dFoot', new THREE.BufferAttribute(F, 1)); g.userData.s3dFootOf = si; g.userData.s3dFootAny = some;
      }
      if (!g.userData.s3dFootAny) return;
      for (const m of [].concat(o.material || [])) {
        if (!m || !(m.isMeshStandardMaterial || m.isMeshPhongMaterial || m.isMeshLambertMaterial || m.isMeshBasicMaterial)) continue;
        n++;
        if (footUps.has(m)) { footUps.get(m).most = deep; continue; }
        const f = {u: {value: 0}, most: deep}, before = m.onBeforeCompile, key = m.customProgramCacheKey;
        footUps.set(m, f);
        m.onBeforeCompile = (s, r) => {
          before?.call(m, s, r);
          s.uniforms.s3dFootUp = f.u;
          s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float s3dFoot;\nuniform float s3dFootUp;')
            .replace('#include <project_vertex>', '#include <project_vertex>\n  gl_Position.z -= s3dFoot * s3dFootUp * gl_Position.w;');
        };
        m.customProgramCacheKey = () => (key ? key.call(m) : '') + '|s3d-foot';
        m.needsUpdate = true;
      }
    };
    const walk = o => { if (roots.has(o) || (o.isMesh && o.userData.s3dStandIn)) return; if (o.isSkinnedMesh && o.userData.sgLayer === LOWER && o.geometry) one(o, most.skin); for (const c of o.children) walk(c); };
    walk(base.root);
    for (const s of v.slots.values()) if (s.root && (s.layer === TIGHTS || s.layer === SOCKS)) s.root.traverse(o => { if (o.isSkinnedMesh && o.geometry) one(o, most.over); });
    return n;
  }
  const footUp = m => footUps.get(m) || null;
  const guidOf = file => (/(?:^|[_/])([0-9a-f]{8,16})\.[a-z0-9.]*glb$/i.exec(String(file || '')) || [])[1] || '';

  // ---- the body is always whole (the owner, 2026-12-22: "in the dummy, nothing is cut ... the dummy have to be like fully"). The
  // look of another person brings its own body skin. Measured on the files:
  //   - 92 of Lucia's 512 looks (the story's people) have a body the game cut to that person's own clothes: a strip under the
  //     chest is missing all around, chest and arms have no picture (one flat colour, far lighter than face and legs), and the
  //     vertices have no region numbers, so no piece's mask hides any of it;
  //   - the background people (420 of hers, 584 of Jason's) have the whole body, but under names the index gives no layer for (no
  //     masks, no stand-in, no tattoos on it), and in one light default colour, also under a dark face.
  // So here: a body part without its layer gets it (by the bones that move it); a part that is cut, or has no picture, makes way
  // for the player's own whole one, on the look's skeleton (the look is worn on the player's skeleton in the game too); and the
  // skin's colour goes on from the face: each part is multiplied so that both sides of the seam above it match (head to upper
  // body at the neck, upper to lower at the waist). opt: {own: () => Promise of the player's own body as viewer3d parses it,
  // layers: its meshes' layers (the index), alive: () => bool}. Answers {named, filled: ['upper', 'lower'], tone: {upper, lower}}
  const UPPER = 'b4d9d470', LOWER = 'e0622b84', SKIN = /(?:^|[/_])210fbc6a$/i, FACE = /(?:^|[/_])379efcef$/i;
  const WHOLE = Object.freeze({regions: 60, near: 0.012, pairs: 8, same: 0.04, low: 0.06, high: 6, px: 256});   // a whole part has 151-229 region numbers, a cut one none
  const matOf = o => [].concat(o.material || [])[0] || null;
  const isSkin = o => o.isSkinnedMesh && !o.userData.s3dStandIn && o.geometry && o.geometry.index && SKIN.test((matOf(o) || {}).name || '');
  // the bone that moves vertex i most
  function mainBone(o, i) {
    const si = o.geometry.getAttribute('skinIndex'), sw = o.geometry.getAttribute('skinWeight');
    if (!si || !sw) return '';
    let best = 0, w = -1;
    for (let k = 0; k < 4; k++) { const x = sw.getComponent(i, k); if (x > w) { w = x; best = si.getComponent(i, k); } }
    return (o.skeleton.bones[best] && o.skeleton.bones[best].name) || '';
  }
  // which part of the body a skin mesh is: legs or arms move most of it ('' the head's, or nothing of either)
  function partOf(o) {
    const n = o.geometry.getAttribute('position').count, step = Math.max(1, Math.floor(n / 1500));
    let up = 0, low = 0, head = 0;
    for (let i = 0; i < n; i += step) {
      const b = mainBone(o, i);
      if (/Thigh|Calf|Foot|Toe/i.test(b)) low++; else if (/Arm|Hand|Finger|Thumb|Clavicle/i.test(b)) up++; else if (/Head|Neck|Jaw|FACIAL|FB_/i.test(b)) head++;
    }
    return head > up + low ? '' : low > up ? LOWER : up > 0 ? UPPER : '';
  }
  const marksOf = o => { const r = regions(o.geometry); if (!r) return 0; const s = new Set(r); s.delete(0); return s.size; };
  const isWhole = o => marksOf(o) >= WHOLE.regions && !!(matOf(o) || {}).map;
  // a picture's colours, small; null where there is no canvas or the picture can't be read
  function pixels(map) {
    try {
      const W = WHOLE.px, c = typeof document !== 'undefined' && document.createElement ? document.createElement('canvas') : new OffscreenCanvas(W, W);
      c.width = c.height = W;
      const g = c.getContext('2d', {willReadFrequently: true});
      g.drawImage(map.image, 0, 0, W, W);
      const d = g.getImageData(0, 0, W, W).data;
      return d && d.length === W * W * 4 ? d : null;
    } catch { return null; }
  }
  const linear = x => (x /= 255) <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
  const wrap = x => Math.min(WHOLE.px - 1, Math.max(0, Math.floor((x - Math.floor(x)) * WHOLE.px)));
  // the colour of a mesh at vertex i (its picture and its material's own colour), in linear light
  function colours(THREE, o) {
    const m = matOf(o), map = m && m.map, uv = map && o.geometry.getAttribute(map.channel ? 'uv' + map.channel : 'uv'), d = uv && pixels(map);
    if (!d) return null;
    if (map.matrixAutoUpdate !== false && map.updateMatrix) map.updateMatrix();
    const t = new THREE.Vector2(), k = m.color || {r: 1, g: 1, b: 1};
    return i => {
      t.set(uv.getX(i), uv.getY(i));
      if (map.matrix) t.applyMatrix3(map.matrix);
      const at = (wrap(t.y) * WHOLE.px + wrap(t.x)) * 4;
      return [linear(d[at]) * k.r, linear(d[at + 1]) * k.g, linear(d[at + 2]) * k.b];
    };
  }
  // what the colour of `low` is multiplied by so it goes on from `high` where the two meet: the pairs of vertices at one place
  // (in the bind space both files share), the middle of their ratios. null: too few pairs, or a picture that can't be read
  function seam(THREE, high, low) {
    const ca = colours(THREE, high), cb = colours(THREE, low);
    if (!ca || !cb) return null;
    const C = WHOLE.near, grid = new Map(), p = new THREE.Vector3(), q = new THREE.Vector3();
    const pa = high.geometry.getAttribute('position'), pb = low.geometry.getAttribute('position');
    const cell = (x, y, z) => hk(Math.floor(x / C), Math.floor(y / C), Math.floor(z / C));
    for (let i = 0; i < pb.count; i++) { p.fromBufferAttribute(pb, i).applyMatrix4(low.bindMatrix); const k = cell(p.x, p.y, p.z), a = grid.get(k); if (a) a.push(i); else grid.set(k, [i]); }
    const R = [[], [], []];
    for (let i = 0; i < pa.count; i++) {
      p.fromBufferAttribute(pa, i).applyMatrix4(high.bindMatrix);
      let best = -1, near = C;
      for (let x = -1; x <= 1; x++) for (let y = -1; y <= 1; y++) for (let z = -1; z <= 1; z++) for (const j of grid.get(cell(p.x + x * C, p.y + y * C, p.z + z * C)) || []) {
        const d = q.fromBufferAttribute(pb, j).applyMatrix4(low.bindMatrix).distanceTo(p);
        if (d < near) { near = d; best = j; }
      }
      if (best < 0) continue;
      const a = ca(i), b = cb(best);
      for (let c = 0; c < 3; c++) if (b[c] > 0.002) R[c].push(a[c] / b[c]);
    }
    if (R.some(r => r.length < WHOLE.pairs)) return null;
    return R.map(r => Math.min(WHOLE.high, Math.max(WHOLE.low, r.sort((x, y) => x - y)[r.length >> 1])));
  }
  async function whole(THREE, v, opt = {}) {
    const base = v.base && v.base.root, out = {named: 0, filled: [], tone: {}};
    if (!base) return out;
    const alive = typeof opt.alive === 'function' ? opt.alive : () => true;
    for (const o of meshesOf(base)) if (isSkin(o) && !o.userData.sgLayer) { const l = partOf(o); if (l) { o.userData.sgLayer = l; out.named++; } }
    const list = l => meshesOf(base).filter(o => isSkin(o) && o.userData.sgLayer === l);
    const need = [UPPER, LOWER].filter(l => { const a = list(l); return a.length && !a.some(isWhole); });
    if (need.length && typeof opt.own === 'function') {
      const obj = await opt.own();
      if (!obj || !alive() || !v.base || v.base.root !== base) return out;
      const layers = opt.layers || {}, mine = new Map();
      for (const o of meshesOf(obj)) {
        const k = Object.keys(layers).find(g => o.name.startsWith(g)), l = isSkin(o) ? (k && layers[k]) || partOf(o) : '';
        if (need.includes(l) && isWhole(o) && !mine.has(l)) mine.set(l, o); else if (o.parent) { o.parent.remove(o); free(o); }
      }
      if (mine.size && v.bindToBase(obj)) {
        // the bones the look's file lacks (viewer3d copies them under their parent) belong to the body from now on: poses, shapes and clothes find them
        for (const b of (obj.userData && obj.userData.sgGrafted) || []) if (!v.base.bones.has(b.name)) { v.base.bones.set(b.name, b); v.base.rest.set(b.name, [b.position.clone(), b.quaternion.clone(), b.scale.clone()]); }
        for (const [l, o] of mine) {
          for (const was of list(l)) { was.parent.remove(was); free(was); }
          obj.updateMatrixWorld(true);
          o.parent.remove(o);
          o.userData.sgLayer = l; o.userData.s3dOwn = true;
          base.add(o);
          out.filled.push(l === UPPER ? 'upper' : 'lower');
        }
      }
    }
    // one skin: from the face down
    const face = meshesOf(base).find(o => o.isSkinnedMesh && o.geometry && FACE.test((matOf(o) || {}).name || ''));
    let above = face || null;
    for (const [l, name] of [[UPPER, 'upper'], [LOWER, 'lower']]) {
      const here = list(l), main = here.find(isWhole) || here[0];
      const k = above && main ? seam(THREE, above, main) : null;
      if (k && k.some(x => Math.abs(x - 1) > WHOLE.same)) { for (const o of here) for (const m of [].concat(o.material)) if (m.color) { m.color.r *= k[0]; m.color.g *= k[1]; m.color.b *= k[2]; } out.tone[name] = k; }
      if (main) above = main;
    }
    base.userData.s3dWhole = out;
    return out;
  }
  // 2026-12-23 MATCH BODY TO FACE (the owner: "you put a face of a black dude, but the body stays white"). whole() lets the skin go on from the
  // face, but the game does not: with only the face of a person the body keeps its own skin (the player's), or one of the game's body skins put
  // on with it (engine/look_skin.py). So the page says which colour the body has (tone: '#rrggbb', or {upper, lower}), and each part of the
  // body's skin is multiplied so that the middle of its picture is that colour. null: as the look's file and whole() have it. Answers how many
  // parts are in that colour
  function skin(THREE, v, tone) {
    const base = v && v.base && v.base.root, HEX = /^#[0-9a-f]{6}$/i;
    let n = 0;
    if (!base) return n;
    for (const [l, name] of [[UPPER, 'upper'], [LOWER, 'lower']]) {
      const t = tone && (typeof tone === 'string' ? tone : tone[name]), want = HEX.test(t || '') ? new THREE.Color(t) : null;
      for (const o of meshesOf(base)) {
        if (!isSkin(o) || o.userData.sgLayer !== l) continue;
        for (const m of [].concat(o.material)) {
          if (!m || !m.color || (m.userData && m.userData.s3dMore)) continue;      // (2026-12-24 a torso of another body, the alien's: its own colour)
          const U = m.userData || (m.userData = {}), was = U.s3dSkinWas || (U.s3dSkinWas = [m.color.r, m.color.g, m.color.b]);
          if (!want) { m.color.r = was[0]; m.color.g = was[1]; m.color.b = was[2]; continue; }
          const mid = U.s3dSkinMid || (U.s3dSkinMid = middle(THREE, o, m));
          m.color.r = want.r / mid[0]; m.color.g = want.g / mid[1]; m.color.b = want.b / mid[2];
          n++;
        }
      }
    }
    return n;
  }
  // the middle colour of a skin's own picture where the mesh uses it (in linear light); a part without a picture: white
  function middle(THREE, o, m) {
    const at = m.map ? colours(THREE, {geometry: o.geometry, material: {map: m.map, color: null}}) : null, R = [[], [], []];
    if (at) { const n = o.geometry.getAttribute('position').count, step = Math.max(1, Math.floor(n / 900)); for (let i = 0; i < n; i += step) at(i).forEach((x, c) => R[c].push(x)); }
    return R.map(r => r.length ? Math.max(0.004, r.sort((x, y) => x - y)[r.length >> 1]) : 1);
  }
  const free = o => { try { o.geometry.dispose(); for (const m of [].concat(o.material || [])) { for (const x of Object.values(m)) if (x && x.isTexture) x.dispose(); m.dispose(); } } catch { /* a part never drawn */ } };

  // ---- never bare: a plain top and shorts, made from the body's own skin meshes (the same skeleton, so they follow
  // the pose and a body shape), drawn a little in front of the skin. need {chest, hips}: which of the two to show. Made
  // once per body, then only shown or hidden. Answers true when one is shown. 2026-12-22: cut to shape per pixel, by the place on the
  // body (coverMat): straight hems, a neckline and two straps, where whole triangles gave torn edges with skin between them
  // by place in the body's own space (measured on both bodies: the pelvis bone, the upper arm's joint): the vest from a hand
  // under the breasts to the shoulders, inside the arm joints; the shorts from the waist to the upper thigh. Never the arms,
  // hands, neck or head (a vertex goes by the bone that moves it most)
  const BAND = {never: /Arm|Hand|Finger|Thumb|Neck|Head|Calf|Foot|Toe/i, chestLow: 0.19, chestTop: 0.005, chestIn: 0.01, hipsLow: 0.21, hipsTop: 0.12, hipsTopJason: 0.03, hipsX: 0.26,
    strap: [0.062, 0.092, 0.14], scoop: 0.03, hem: 0.012, out: 0.0024};   // the straps' inner and outer edge and how far up they go; the neckline's depth; the hem's height; how far off the skin
  // 2026-12-25 (the owner, Out of Towner on Lucia: "the grey suit looks torn"): the suit lay over the body it was first made from, while the
  // skin drawn was another one (a torso or legs of another body, a person's own body skin piece: their shape, bigger at chest and hips), and
  // that skin came through it in patches. Now each skin mesh drawn has its own suit, made from its own points (the same sliders, body shape,
  // pose and heels move both), shown only while that skin is drawn; and the skin under the suit is not drawn at all (skinCut), so no shape
  // change can bring it through. SKIN_KIND / SKIN_CAT: the slots that are skin (Save Garage's body pieces, our list's torsos and legs)
  const SKIN_KIND = new Set(['body upper', 'body lower']), SKIN_CAT = new Set(['3817131d', '44925bfd']);
  // the places of the two bands in the body's own space, once per body: {chest: [low, high, side], hips: [low, high, side], Rinv}, or null
  function bandAt(THREE, v) {
    const base = v.base.root;
    if (base.userData.s3dBandAt !== undefined) return base.userData.s3dBandAt;
    base.updateMatrixWorld(true);
    const Rinv = base.matrixWorld.clone().invert(), at = n => { const b = v.base.bones.get(n); return b ? b.getWorldPosition(new THREE.Vector3()).applyMatrix4(Rinv) : null; };
    const pelvis = at('SKEL_Pelvis'), arm = at('SKEL_L_UpperArm') || at('SKEL_R_UpperArm');
    if (!pelvis || !arm) return (base.userData.s3dBandAt = null);
    return (base.userData.s3dBandAt = {Rinv, chest: [pelvis.y + BAND.chestLow, arm.y - BAND.chestTop, Math.abs(arm.x) - BAND.chestIn],
      hips: [pelvis.y - BAND.hipsLow, pelvis.y + (v.s3dWho === 'jason' ? BAND.hipsTopJason : BAND.hipsTop), BAND.hipsX]});   // (2026-12-23 TATTOO: Jason's grey shorts end below his stomach, so its tattoos show; covered front and back to the upper thigh)
  }
  // one skin mesh's part of the bands, kept until its points or triangles are other ones: {o, base, at (s3dAt), keep (s3dKeep: 1 off the
  // limbs), chest, hips: its skin's triangles there (bare()), top, shorts: every triangle that touches them (the suit; its shader cuts it)}
  const banded = new WeakMap();
  function bandOf(THREE, o, B, base) {
    const g = o.geometry, si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight'), pos = g.getAttribute('position'), all = o.userData.sgIndex || (g.index && g.index.array);
    if (!si || !sw || !pos || !all || !o.skeleton) return null;
    const had = banded.get(o);
    if (had && had.pos === pos && had.all === all && had.B === B) return had.one;
    const P = home(pos), mm = new THREE.Matrix4().multiplyMatrices(B.Rinv, o.matrixWorld), p = new THREE.Vector3(), {chest, hips} = B;   // (the file's own places: the cut stays where it is under any body shape)
    const part = new Int8Array(pos.count), at = new Float32Array(pos.count * 2), keep = new Float32Array(pos.count), limb = new Uint8Array(pos.count);   // part: 1 chest, 2 hips, 0 neither
    for (let i = 0; i < pos.count; i++) {
      p.fromBufferAttribute(P, i).applyMatrix4(mm);
      at[i * 2] = p.x; at[i * 2 + 1] = p.y;
      if (BAND.never.test(mainBone(o, i))) { limb[i] = 1; continue; }
      keep[i] = 1;
      const x = Math.abs(p.x);
      part[i] = p.y >= chest[0] && p.y <= chest[1] && x <= chest[2] ? 1 : p.y >= hips[0] && p.y < hips[1] && x <= hips[2] ? 2 : 0;
    }
    const one = {o, base, at: new THREE.BufferAttribute(at, 2), keep: new THREE.BufferAttribute(keep, 1), chest: [], hips: [], top: [], shorts: []};
    const touch = (a, b, c, lo, hi, side) => {
      const y = [at[a * 2 + 1], at[b * 2 + 1], at[c * 2 + 1]], x = [at[a * 2], at[b * 2], at[c * 2]].map(Math.abs);
      return Math.max(...y) >= lo && Math.min(...y) <= hi && Math.min(...x) <= side;
    };
    for (let t = 0; t < all.length; t += 3) {
      const a = all[t], b = all[t + 1], c = all[t + 2], n = part[a];
      if (n && part[b] === n && part[c] === n) one[n === 1 ? 'chest' : 'hips'].push(a, b, c);
      if (limb[a] && limb[b] && limb[c]) continue;
      if (touch(a, b, c, chest[0], chest[1] + BAND.strap[2], chest[2])) one.top.push(a, b, c);
      if (touch(a, b, c, hips[0], hips[1], hips[2])) one.shorts.push(a, b, c);
    }
    banded.set(o, {pos, all, B, one});
    return one;
  }
  // the skin drawn now and its bands: [one], with .chest and .hips the bands' places, or null. The body's own skin (not the head) and the
  // skin slots worn; a whole body of another stands alone (ui/stage3d-more.js after(): no stand-in on it)
  function bands(THREE, v) {
    const base = v.base && v.base.root;
    if (!base) return null;
    const B = bandAt(THREE, v);
    if (!B) return null;
    const roots = new Set([...v.slots.values()].map(s => s.root)), skin = [];
    const walk = (o, own) => { if ((o.isMesh && o.userData.s3dStandIn) || (o !== own && roots.has(o))) return;   /* (the body's root keeps the suits' list under the same name) */ if (o.isSkinnedMesh && (own !== base || (o.userData.sgLayer && o.userData.sgLayer !== HEAD)) && o.geometry && o.geometry.index) skin.push([o, own === base]); for (const c of o.children) walk(c, own); };
    walk(base, base);
    for (const s of v.slots.values()) if (s.root && !s.hidden && (SKIN_KIND.has(s.kind) || (s.more && SKIN_CAT.has(s.more.cat) && !s.more.whole))) walk(s.root, s.root);
    base.updateMatrixWorld(true);
    const out = [];
    for (const [o, own] of skin) { const one = bandOf(THREE, o, B, own); if (one && (one.top.length || one.shorts.length)) out.push(one); }
    out.chest = B.chest; out.hips = B.hips;
    return out;
  }
  // the GLSL of the cut, for the suit and the skin under it: how far inside the band a place in the body's own space is (below 0: outside)
  const CUT_GLSL = (() => {
    const [a, b, up] = BAND.strap.map(x => x.toFixed(3));
    return `float s3dCutIn(vec4 s3dBand, vec2 s3dP) {
  float s3dX = abs(s3dP.x), s3dTop = s3dBand.y - s3dBand.w * ${BAND.scoop.toFixed(3)} * (1.0 - smoothstep(0.0, ${a}, s3dX));
  if (s3dBand.w > 0.5 && s3dX > ${a} && s3dX < ${b}) s3dTop += ${up};
  return s3dX > s3dBand.z ? -1.0 : min(s3dP.y - s3dBand.x, s3dTop - s3dP.y);
}`;
  })();
  // the cover's cloth. band: [low, high, side, 1 the top (neckline and straps) | 0 the shorts], in the body's own place at rest (s3dAt)
  function coverMat(THREE, band) {
    const mat = new THREE.MeshStandardMaterial({color: 0x3a3745, roughness: 0.9, metalness: 0, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -6});
    mat.userData.s3dStandIn = true;
    mat.onBeforeCompile = s => {
      s.uniforms.s3dBand = {value: new THREE.Vector4(...band)};
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 s3dAt;\nvarying vec2 vS3dAt;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>\nvS3dAt = s3dAt;\ntransformed += normal * ${BAND.out.toFixed(4)};`);
      const hem = BAND.hem.toFixed(3);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec4 s3dBand;\nvarying vec2 vS3dAt;\n' + CUT_GLSL)
        .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
  float s3dIn = s3dCutIn(s3dBand, vS3dAt);
  if (s3dIn < 0.0) discard;`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n  diffuseColor.rgb *= 1.0 + 0.55 * (1.0 - smoothstep(${hem} - 0.0015, ${hem}, s3dIn));`);
    };
    mat.customProgramCacheKey = () => 's3d-cover-3';
    return mat;
  }
  // the skin under a suit shown is not drawn (1.5 mm inside the cut, in every triangle the suit has: one point off the limbs; the suit lies over
  // every place of it). U: the body's
  // uniforms {a: the top's band, b: the shorts', on: (top shown, shorts shown)}, shared by all its skin; the skin's own shader stays
  // as it was besides (the tattoos are drawn on the skin around it, as before)
  const CUT_IN = 0.0015, cuts = new WeakMap();                 // cuts: a skin's material -> its body's uniforms (never in its userData: a copy of the material would carry them along)
  function skinCut(THREE, one, U) {
    const o = one.o, g = o.geometry;
    if (g.getAttribute('s3dAt') !== one.at) { g.setAttribute('s3dAt', one.at); g.setAttribute('s3dKeep', one.keep); }
    for (const m of [].concat(o.material || [])) {
      if (!m || cuts.get(m) === U || !(m.isMeshStandardMaterial || m.isMeshPhongMaterial || m.isMeshLambertMaterial || m.isMeshBasicMaterial)) continue;
      const first = !cuts.has(m), before = m.onBeforeCompile, key = m.customProgramCacheKey;
      cuts.set(m, U);
      if (!first) { m.needsUpdate = true; continue; }         // (the same material on a new body: its shader asks for that body's uniforms again)
      m.onBeforeCompile = (s, r) => {
        before?.call(m, s, r);
        const u = cuts.get(m); Object.assign(s.uniforms, {s3dCutA: u.a, s3dCutB: u.b, s3dCutOn: u.on});
        s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 s3dAt;\nattribute float s3dKeep;\nvarying vec2 vS3dCutAt;\nvarying float vS3dKeep;')
          .replace('#include <begin_vertex>', '#include <begin_vertex>\nvS3dCutAt = s3dAt;\nvS3dKeep = s3dKeep;');
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec4 s3dCutA;\nuniform vec4 s3dCutB;\nuniform vec2 s3dCutOn;\nvarying vec2 vS3dCutAt;\nvarying float vS3dKeep;\n' + CUT_GLSL)
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
  if (vS3dKeep > 0.001 && ((s3dCutOn.x > 0.5 && s3dCutIn(s3dCutA, vS3dCutAt) > ${CUT_IN.toFixed(4)}) || (s3dCutOn.y > 0.5 && s3dCutIn(s3dCutB, vS3dCutAt) > ${CUT_IN.toFixed(4)}))) discard;`);
      };
      m.customProgramCacheKey = () => (key ? key.call(m) : '') + '|s3d-skincut';
      m.needsUpdate = true;
    }
  }
  // is this mesh drawn: shown up to the scene, not hidden by the fit (sgHidden) and not culled away whole
  const drawnNow = o => { for (let x = o; x; x = x.parent) if (!x.visible) return false; const g = o.geometry; return o.userData.sgHidden !== true && o.userData.s3dCount !== 0 && !(g.index && g.index.count === 0) && g.drawRange.count !== 0; };
  const suits = new WeakMap();                                 // skin mesh -> {one, chest, hips: its suit meshes (or null)}
  function standIn(THREE, v, need = {}) {
    const base = v.base && v.base.root;
    if (!base) return false;
    let made = base.userData.s3dStandIn;
    const want = !!(need.chest || need.hips);
    if (!made && !want) return false;
    const list = bands(THREE, v);
    if (!list) return false;
    made ||= base.userData.s3dStandIn = {chest: [], hips: []};
    const U = base.userData.s3dCutU ||= {a: {value: new THREE.Vector4(...list.chest, 1)}, b: {value: new THREE.Vector4(...list.hips, 0)}, on: {value: new THREE.Vector2(0, 0)}, mats: null};
    U.mats ||= {chest: coverMat(THREE, [...list.chest, 1]), hips: coverMat(THREE, [...list.hips, 0])};
    let on = false;
    const seen = new Set();
    for (const one of list) {
      const o = one.o;
      let s = suits.get(o);
      if (s && s.one !== one) { for (const key of ['chest', 'hips']) if (s[key]) { s[key].removeFromParent(); s[key].geometry.dispose(); } s = null; suits.delete(o); }   // (its points or triangles are new: made again)
      if (!s && want) {
        s = {one, chest: null, hips: null};
        for (const key of ['chest', 'hips']) {
          const g = o.geometry, tri = one[key === 'chest' ? 'top' : 'shorts'];
          if (!tri.length) continue;
          const g2 = new THREE.BufferGeometry();
          for (const a of ['position', 'normal', 'skinIndex', 'skinWeight']) if (g.getAttribute(a)) g2.setAttribute(a, g.getAttribute(a));   // (the skin's own: a body shape moves both)
          g2.setAttribute('s3dAt', one.at);
          g2.setIndex(tri);
          const m = new THREE.SkinnedMesh(g2, U.mats[key]);
          m.bind(o.skeleton, o.bindMatrix);
          m.frustumCulled = false; m.castShadow = true; m.receiveShadow = true; m.visible = false;
          m.userData.s3dStandIn = key;
          s[key] = m; made[key].push(m);
        }
        suits.set(o, s);
      }
      if (!s) continue;
      const shown = drawnNow(o);
      let any = false;
      for (const key of ['chest', 'hips']) {
        const m = s[key];
        if (!m) continue;
        const g = o.geometry, g2 = m.geometry;
        for (const a of ['position', 'normal', 'skinIndex', 'skinWeight']) if (g.getAttribute(a) && g2.getAttribute(a) !== g.getAttribute(a)) g2.setAttribute(a, g.getAttribute(a));   // (an attribute put there anew)
        if (m.skeleton !== o.skeleton || !m.bindMatrix.equals(o.bindMatrix)) m.bind(o.skeleton, o.bindMatrix);   // (the skin bound to other bones: a person's look on the player's)
        if (m.parent !== o.parent && o.parent) o.parent.add(m);
        m.position.copy(o.position); m.quaternion.copy(o.quaternion); m.scale.copy(o.scale);
        m.visible = !!need[key] && shown; on ||= m.visible; any ||= m.visible; seen.add(m);
      }
      if (any) skinCut(THREE, one, U);
    }
    for (const key of ['chest', 'hips']) { made[key] = made[key].filter(m => m.parent); for (const m of made[key]) if (!seen.has(m)) m.visible = false; }   // (the suits of skin not drawn now)
    U.on.value.set(on && need.chest ? 1 : 0, on && need.hips ? 1 : 0);
    return on;
  }
  // what covers chest and hips: the slots of the stage's index (top, outer and full the chest; bottom and full the hips)
  const COVERS = {chest: new Set(['top', 'outer', 'full']), hips: new Set(['bottom', 'full'])};
  // which of chest and hips is bare (review 2026-12-16: by the slot name alone a teddy, a bustier or a fishnet top in the
  // index slot 'accessory' left the chest "bare", and the grey vest went over them). opt: {pieces: [{slot, s}] drawn now
  // (s: the viewer's slot), parts: ['chest', 'hips'] to look at}. A part is covered when a drawn piece's slot is one of
  // COVERS, or when the drawn pieces' masks (and the cover pass) together take away at least BARE_MIN of the skin there
  const BARE_MIN = 0.05;
  function bare(THREE, v, opt = {}) {
    const out = {chest: false, hips: false}, pieces = Array.isArray(opt.pieces) ? opt.pieces : [];
    const want = (Array.isArray(opt.parts) ? opt.parts : ['chest', 'hips']).filter(p => COVERS[p] && !pieces.some(x => COVERS[p].has(x.slot)));
    if (!want.length) return out;
    const list = v.base && v.base.root ? bands(THREE, v) : null;
    const hides = pieces.flatMap(x => (x.s && Array.isArray(x.s.hides) ? x.s.hides : []).filter(realMask));
    for (const part of want) {
      let all = 0, hid = 0;
      for (const one of list || []) {
        if (!one.base) continue;                     // (2026-12-25 a skin slot's suit: the masks name the body's own skin only)
        const tri = one[part], o = one.o, g = o.geometry, layer = o.userData.sgLayer, r = layer ? regions(g) : null;
        if (!tri.length) continue;
        all += tri.length / 3;
        let hide = null;
        if (r) for (const h of hides) if (h[0] === layer) { const b = maskBits(h[1]); hide ||= new Uint8Array(256); for (let n = 1; n < 256; n++) hide[n] |= b[n]; }
        const cov = o.userData.s3dCover instanceof Uint8Array && o.userData.s3dCover.length === g.getAttribute('position').count ? o.userData.s3dCover : null;
        if (!hide && !cov) continue;
        for (let t = 0; t < tri.length; t += 3) {
          const a = tri[t], b = tri[t + 1], c = tri[t + 2];
          if ((hide && hide[r[a]] && hide[r[b]] && hide[r[c]]) || (cov && cov[a] && cov[b] && cov[c])) hid++;
        }
      }
      out[part] = !(all && hid >= all * BARE_MIN);
    }
    return out;
  }

  window.Stage3DFit = Object.freeze({_opt: OPT, cull, cover, coverNow, pause, hem, spots, tuck, tuckOn, body, shape, home, layers, hats, headCentre, high, raised, stand, lifted, feet, footDepth, footUp, whole, skin, standIn, bare, guidOf, COVERS, BARE_MIN, HEEL, COVER, HAT, INSET, INSET_MAX,
    WHOLE, _maskBits: maskBits, _bin: bin, _rays: rays, _crown: crown, _seam: seam, _partOf: partOf});
})();
