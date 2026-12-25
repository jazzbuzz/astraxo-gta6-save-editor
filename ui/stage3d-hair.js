'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2.2.0 The hair on the 3D figure (2026-12-22, the owner: "her hair, why is it missing and only from the back?"). A strand in the
// files has few points, and the straight pieces between them cut through the head: the hair on top was drawn under the skin, only
// the tail behind the head showed. ui/stage3d.js calls this file when it is there; without it the strands are drawn as they come.
//   comb(THREE, v, root, true, clothes, neck, front)   every strand of a hair file: a smooth curve through its own points with a fine tip, and no
//                          point under the skin or the clothes (a hair keeps its place over them when it has one); near them it is a little darker,
//                          no two are quite the same brown. From the file's own points each time, so a new body starts afresh.
//                          neck: bandanas and neck gaiters, the hair lies on them and a beard under them; front: a Set, the tops
//                          that are drawn nearer than they are, and the hair on them with them.
//                          Among the brows and lashes some files hold long loose hairs (Lucia's own: 55): those are left out
//   light(THREE, v, root)  the strands take the stage's light (bright across the hair, a soft shine, dark on the far side) and sway
//   turned(v, angle, now)  the figure turned by this angle: the loose hair stays behind and swings back; answers true while it moves
// Hair drawn as a mesh is left alone; brows and lashes keep their points and colours.
(() => {
  if (window.Stage3DHair) return;
  // lengths in metres. step: the length of a piece of the curve, bend: the most it turns by (radians); most: pieces of one hair file, by
  // the stage's quality; twin: a file with fewer strands than this gets each one twice in high quality, side apart, thin as wide;
  // cell and near: how far the skin is looked for; low + spread: how far over the skin a strand lies at least (each its own); root: the
  // first bit of a strand rises from the skin; ball: the skin looked at around the middle of the head, and far: at most so much of it for hair that
  // hangs lower (2026-12-25 the owner's braids went into a crop top 30 cm under the head and came out at its hem); free: a loose end this long sways
  // fully; brow: longer than this is no brow and no lash; even: how much of the file's own light and dark stays (1: all of it); few: a
  // piece of fewer strands, in a file with 40 times as many, is a few loose hairs at the face and the neck: on a figure of this size they are
  // scratches on the skin ("I can see some lines"), left out; curl: a zigzag of pieces shorter than this is a curl; shade: hair with hair
  // all around it is this much darker, looked at in cells of den; short: a hair shorter than this goes in under a collar; beside: a place
  // so near to a point of its cloth is in it or under it; deep: a strand this far under the skin or the clothes keeps its way out for the next points
  // (they may be too deep for near), hang: come out by itself it goes back to its own place over this length, so it hangs down from the chest
  const SET = Object.freeze({step: 0.007, bend: 0.3, most: {hd: 150000, web: 80000, simple: 40000}, twin: 9000, side: 0.0016, thin: 0.72, cell: 0.014, near: 0.026,
    low: 0.0009, spread: 0.0024, root: 0.012, ball: 0.3, far: 0.6, free: 0.2, touch: 0.012, short: 0.07, beside: 0.008, brow: 0.03, even: 0.55, few: 80, curl: 0.03, shade: 0.62, den: 0.009, deep: 0.008, hang: 0.15});
  const isLine = o => o.isLineSegments2 === true && !!o.geometry && !!o.geometry.getAttribute('instanceStart'), isBrow = o => /brow|lash/i.test(o.name || '');
  const isHair = o => isLine(o) && !isBrow(o);
  const noise = k => { const x = Math.sin(k * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); };

  // what a strand can lie on: the skin around the head, and the clothes at the neck and the shoulders (long hair sank into a jacket), each
  // as its points with the way out, in the body's space, in a grid of cells. Worked out again for a new body, pose or top
  const meshesIn = r => { const list = []; r.traverse(o => { if (o.isMesh) list.push(o); }); return list; };
  const bodyOf = v => { const worn = new Set([...v.slots.values()].map(s => s.root)), list = [], walk = o => { if (worn.has(o)) return; if (o.isMesh && o.visible && !o.userData.s3dStandIn) list.push(o); for (const c of o.children) walk(c); }; walk(v.base.root); return list; };
  // reach: how far the hair hangs from the middle of the head (reachOf)
  function skin(THREE, v, clothes = [], reach = 0) {
    const base = v.base && v.base.root, F = window.Stage3DFit, c0 = base && F && F.headCentre ? F.headCentre(THREE, v) : null;
    if (!base || !c0) return null;
    const U = base.userData, was = U.s3dSkin, R = Math.min(SET.far, Math.max(SET.ball, reach, was ? was.R : 0));      // (once so far, for this body it stays so far)
    const shape = U.s3dShape || 0;                       // (2026-12-25 how often the body sliders have moved this body: ui/stage3d-body.js)
    if (was && was.shape !== shape && was.pose === v.base.pose && was.R >= R) {
      base.updateWorldMatrix(true, true);
      const to = base.matrixWorld.clone().invert(), on = new Set([...v.slots.values()].map(s => s.root));
      if (was.body && was.body.at === placed(THREE, bodyOf(v), to, was.centre, was.R) && [...was.at].every(([r, m]) => !on.has(r) || m === placed(THREE, meshesIn(r), to, was.centre, was.R))) was.shape = shape;       // (what the hair lies on is where it was: the sliders of legs, of a waist)
    }
    const all = was && was.pose === v.base.pose && was.R >= R && was.shape === shape ? was : (U.s3dSkin = {pose: v.base.pose, R, shape, centre: c0.clone(), body: null, of: new Map(), at: new Map(), sets: []});
    const had = all.sets.find(S => S.clothes.length === clothes.length && S.clothes.every((x, i) => x === clothes[i]));
    if (had) return had;
    base.updateWorldMatrix(true, true);
    const inv = base.matrixWorld.clone().invert(), worn = new Set([...v.slots.values()].map(s => s.root));
    if (!all.body) {
      const list = bodyOf(v);
      for (const o of list) if (F.tuckOn && o.geometry.getAttribute('position').s3dTuck) F.tuckOn(o.geometry, null);   // (an ear under the last hat: hats() comes after this)
      all.body = {grid: grid(THREE, list, inv, c0, all.R), at: placed(THREE, list, inv, all.centre, all.R)};
    }
    for (const r of all.of.keys()) if (!worn.has(r)) { all.of.delete(r); all.at.delete(r); }
    for (const r of clothes) if (!all.of.has(r)) { r.updateWorldMatrix(true, true); all.of.set(r, grid(THREE, meshesIn(r), inv, c0, all.R)); all.at.set(r, placed(THREE, meshesIn(r), inv, all.centre, all.R)); }
    // key: this body in this pose (not its legs: another shoe turns the feet) with these clothes, by the places at rest: worked out through the bones they differ in
    // the seventh digit from one time to the next
    const key = [all.R, JSON.stringify(all.pose, (k, x) => (typeof x === 'number' ? Math.round(x * 1e4) : /Thigh|Knee|Calf|Ankle|Heel|Foot|Toe/i.test(k) ? undefined : x)), c0.toArray().map(x => Math.round(x * 1e4)).join(), all.body.at, ...clothes.map(r => all.at.get(r))].join('|');
    const S = {clothes: [...clothes], centre: c0.clone(), layers: [all.body.grid, ...clothes.map(r => all.of.get(r))], key, hit: null, n: 0};
    all.sets = [S, ...all.sets].slice(0, 2);     // two: the hair lies on a bandana, the beard under it
    return S;
  }
  // a short name for where the points of these meshes around the head are, at rest and as the body sliders have them (to a tenth of a millimetre): the breath
  // turns the bones all the time, so the places as drawn are never the same twice
  function placed(THREE, meshes, inv, c0, R) {
    const M = new THREE.Matrix4(), V = new THREE.Vector3(), far = (R + 0.1) * (R + 0.1);
    let h = 0x811c9dc5, g = 0x9e3779b1, k = 0;
    for (const o of meshes) {
      const pos = !o.isLineSegments2 && o.geometry && o.geometry.getAttribute('position');
      if (!pos) continue;
      M.multiplyMatrices(inv, o.matrixWorld);
      for (let i = 0; i < pos.count; i++) {
        V.fromBufferAttribute(pos, i).applyMatrix4(M);
        if (V.distanceToSquared(c0) > far) continue;
        k++;
        for (const x of [V.x, V.y, V.z]) { const q = Math.round(x * 10000); h = Math.imul(h ^ q, 0x01000193); g = Math.imul(g + q, 0x85ebca6b) ^ (g >>> 13); }
      }
    }
    return h + '.' + g + '.' + k;
  }
  // how far the points of these strands are from the middle of the head, and as much as a strand looks around itself
  function reachOf(THREE, v, lines) {
    const base = v.base && v.base.root, F = window.Stage3DFit, c0 = base && F && F.headCentre ? F.headCentre(THREE, v) : null;
    if (!c0) return 0;
    const inv = base.matrixWorld.clone().invert(), p = new THREE.Vector3();
    let most = 0;
    for (const o of lines) {
      o.updateWorldMatrix(true, false);
      const m = inv.clone().multiply(o.matrixWorld), key = m.elements.join() + '|' + c0.toArray().join(), P = rawOf(o).P;
      let r = o.userData.s3dReach;
      if (!r || r.key !== key) { let far = 0; for (let i = 3; i < P.length; i += 6) far = Math.max(far, p.set(P[i], P[i + 1], P[i + 2]).applyMatrix4(m).distanceToSquared(c0)); r = o.userData.s3dReach = {key, far: Math.sqrt(far)}; }
      most = Math.max(most, r.far);
    }
    return most ? Math.ceil((most + SET.near) / 0.02) * 0.02 : 0;      // (in steps of 2 cm: the breath moves the head a little)
  }
  function grid(THREE, meshes, inv, c0, R = SET.ball) {
    const M = new THREE.Matrix4(), V = new THREE.Vector3(), P = [], N = [];
    for (const o of meshes) {
      const pos = !o.isLineSegments2 && o.geometry && o.geometry.getAttribute('position');
      if (!pos) continue;
      const nor = o.geometry.getAttribute('normal'), n = pos.count, at = new Int32Array(n).fill(-1), first = P.length / 3;
      M.multiplyMatrices(inv, o.matrixWorld);
      for (let i = 0; i < n; i++) {
        V.fromBufferAttribute(pos, i).applyMatrix4(M);
        if (V.distanceToSquared(c0) > (R + 0.1) * (R + 0.1)) continue;   // far from the head: not worth the skinning
        if (o.isSkinnedMesh) { o.getVertexPosition(i, V); V.applyMatrix4(M); }
        if (V.distanceToSquared(c0) > R * R) continue;
        at[i] = P.length / 3; P.push(V.x, V.y, V.z); N.push(0, 0, 0);
      }
      if (P.length / 3 === first) continue;
      const idx = o.userData.sgIndex || (o.geometry.index && o.geometry.index.array), m = idx ? idx.length : n;
      let sign = 0;
      for (let t = 0; t + 2 < m; t += 3) {
        const i = idx ? idx[t] : t, a = at[i], b = at[idx ? idx[t + 1] : t + 1], c = at[idx ? idx[t + 2] : t + 2];
        if (a < 0 || b < 0 || c < 0) continue;
        const ux = P[b * 3] - P[a * 3], uy = P[b * 3 + 1] - P[a * 3 + 1], uz = P[b * 3 + 2] - P[a * 3 + 2];
        const wx = P[c * 3] - P[a * 3], wy = P[c * 3 + 1] - P[a * 3 + 1], wz = P[c * 3 + 2] - P[a * 3 + 2];
        const x = uy * wz - uz * wy, y = uz * wx - ux * wz, z = ux * wy - uy * wx;
        for (const k of [a, b, c]) { N[k * 3] += x; N[k * 3 + 1] += y; N[k * 3 + 2] += z; }
        if (nor) sign += Math.sign(x * nor.getX(i) + y * nor.getY(i) + z * nor.getZ(i));
      }
      if (sign < 0) for (let k = first * 3; k < N.length; k++) N[k] = -N[k];
    }
    const count = P.length / 3, side = Math.ceil(2 * R / SET.cell) + 2;
    if (!count) return null;
    for (let i = 0; i < count; i++) { const l = Math.hypot(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]); if (l > 0) { N[i * 3] /= l; N[i * 3 + 1] /= l; N[i * 3 + 2] /= l; } }
    // the cells: a list of points each (head: the first one, next: the one after)
    const head = new Int32Array(side * side * side).fill(-1), next = new Int32Array(count);
    const x0 = c0.x - R - SET.cell, y0 = c0.y - R - SET.cell, z0 = c0.z - R - SET.cell;
    for (let i = 0; i < count; i++) {
      // not a point of no triangle, nor the inside of a fold (behind the ear, a collar's lining): a hair lies on what faces outwards;
      // on the shoulders that is upwards too
      const ox = P[i * 3] - c0.x, dy = P[i * 3 + 1] - c0.y, oy = Math.max(0, dy), oz = P[i * 3 + 2] - c0.z;
      if (!(N[i * 3] * ox + N[i * 3 + 1] * oy + N[i * 3 + 2] * oz > 0.35 * Math.hypot(ox, oy, oz)) && !(dy < -0.12 && N[i * 3 + 1] > 0.5)) continue;
      const k = Math.floor((P[i * 3] - x0) / SET.cell) + side * (Math.floor((P[i * 3 + 1] - y0) / SET.cell) + side * Math.floor((P[i * 3 + 2] - z0) / SET.cell));
      next[i] = head[k]; head[k] = i;
    }
    // the same cells once more, side by side in memory, each in the order of its list: from (where a cell begins), of (which point), Q (its
    // place). nearest() reads the three cells of a row in one go
    const from = new Int32Array(head.length + 1), of = new Int32Array(count), Q = new Float32Array(count * 3);
    let end = 0;
    for (let k = 0; k < head.length; k++) { from[k] = end; for (let q = head[k]; q >= 0; q = next[q]) { of[end] = q; Q[end * 3] = P[q * 3]; Q[end * 3 + 1] = P[q * 3 + 1]; Q[end * 3 + 2] = P[q * 3 + 2]; end++; } }
    from[head.length] = end;
    const L = {P: Float32Array.from(P), N: Float32Array.from(N), head, from, of, Q, side, x0, y0, z0};
    return L;
  }
  // a short name for a row of numbers: the same numbers, the same name (two sums over their bits)
  function mark(a) {
    if (!a) return '-';
    const u = a instanceof Float32Array ? new Uint32Array(a.buffer, a.byteOffset, a.length) : new Uint32Array(Float32Array.from(a).buffer);
    let h = 0x811c9dc5, g = 0x9e3779b1;
    for (let i = 0; i < u.length; i++) { h = Math.imul(h ^ u[i], 0x01000193); g = Math.imul(g + u[i], 0x85ebca6b) ^ (g >>> 13); }
    return (h >>> 0).toString(36) + '.' + (g >>> 0).toString(36) + '.' + u.length.toString(36) + ';';
  }
  // the point of a layer that is nearest to a place, or -1 when none is near; far2: how far it is, squared
  let far2 = 0;
  function nearest(L, x, y, z) {
    const cx = Math.floor((x - L.x0) / SET.cell), cy = Math.floor((y - L.y0) / SET.cell), cz = Math.floor((z - L.z0) / SET.cell), w = L.side, P = L.Q;
    let hit = -1;
    far2 = SET.near * SET.near;
    if (cx < 0 || cy < 0 || cz < 0 || cx >= w || cy >= w || cz >= w) return hit;
    const i0 = Math.max(0, cx - 1), i1 = Math.min(w - 1, cx + 1), from = L.from, ry = y - L.y0 - cy * SET.cell, rz = z - L.z0 - cz * SET.cell;
    for (let k = Math.max(0, cz - 1); k <= cz + 1 && k < w; k++) for (let j = Math.max(0, cy - 1); j <= cy + 1 && j < w; j++) {
      const oy = j < cy ? ry : j > cy ? SET.cell - ry : 0, oz = k < cz ? rz : k > cz ? SET.cell - rz : 0;        // (how far this row of cells is at least)
      if ((oy * oy + oz * oz) * 0.999 > far2) continue;
      const row = w * (j + w * k);
      for (let q = from[row + i0] * 3, e = from[row + i1 + 1] * 3; q < e; q += 3) {
        const dx = x - P[q], dy = y - P[q + 1], dz = z - P[q + 2], d = dx * dx + dy * dy + dz * dz;
        if (d < far2) { far2 = d; hit = q; }
      }
    }
    return hit < 0 ? -1 : L.of[hit / 3];
  }
  const above = (L, q, x, y, z) => (x - L.P[q * 3]) * L.N[q * 3] + (y - L.P[q * 3 + 1]) * L.N[q * 3 + 1] + (z - L.P[q * 3 + 2]) * L.N[q * 3 + 2];
  // how far a point is over what it can lie on (below zero: under it), and by which point: S.hit (a layer) and S.n; Infinity: nothing
  // near. most: only the first so many layers (1: the skin alone)
  function over(S, x, y, z, most = Infinity) {
    let least = Infinity;
    S.hit = null;
    for (let l = 0; l < S.layers.length && l < most; l++) {
      const L = S.layers[l], hit = L ? nearest(L, x, y, z) : -1;
      if (hit < 0) continue;
      const d = above(L, hit, x, y, z);
      if (d < least) { least = d; S.hit = L; S.n = hit * 3; }
    }
    return least;
  }
  // is this place under one of the clothes (the first so many of them)? Beside a point of its cloth, and not over it
  function under(S, clothes, x, y, z) {
    for (let l = 1; l <= clothes && l < S.layers.length; l++) {
      const L = S.layers[l], hit = L ? nearest(L, x, y, z) : -1;
      if (hit < 0) continue;
      const d = above(L, hit, x, y, z);
      if (d < 0.002 && far2 - d * d < SET.beside * SET.beside) return true;
    }
    return false;
  }

  // a jacket is drawn nearer than it is (stage3d.js outer(): no shirt comes through it), so it covered the hair that lay on its collar
  // and its back. That hair is drawn as much nearer: answers f(x, y, z), whether a place is over one of these tops (front), up to 4.5 cm;
  // looked up once for each cell of 1.5 cm, from one point of the top in each of its cells
  function overOne(S, front) {
    const far = 0.045, cell = 0.015, at = new Map(), known = new Map(), key = (i, j, k) => (i + 512) * 1048576 + (j + 512) * 1024 + (k + 512);
    S.clothes.forEach((r, n) => {
      const L = front.has(r) ? S.layers[n + 1] : null;
      if (L) for (const q of L.head) if (q >= 0) { const k = key(Math.floor(L.P[q * 3] / far), Math.floor(L.P[q * 3 + 1] / far), Math.floor(L.P[q * 3 + 2] / far)); if (!at.has(k)) at.set(k, []); at.get(k).push(L.P[q * 3], L.P[q * 3 + 1], L.P[q * 3 + 2], L.N[q * 3], L.N[q * 3 + 1], L.N[q * 3 + 2]); }
    });
    if (!at.size) return null;
    const find = (x, y, z) => {
      const a = Math.floor(x / far), b = Math.floor(y / far), c = Math.floor(z / far);
      for (let i = a - 1; i <= a + 1; i++) for (let j = b - 1; j <= b + 1; j++) for (let k = c - 1; k <= c + 1; k++) {
        const P = at.get(key(i, j, k));
        for (let q = 0; P && q < P.length; q += 6) {
          const dx = x - P[q], dy = y - P[q + 1], dz = z - P[q + 2], up = dx * P[q + 3] + dy * P[q + 4] + dz * P[q + 5];
          if (up > -0.004 && up < far && Math.sqrt(Math.max(0, dx * dx + dy * dy + dz * dz - up * up)) < 0.012 + 0.4 * Math.max(0, up)) return true;
        }
      }
      return false;
    };
    return (x, y, z) => {
      const i = Math.floor(x / cell), j = Math.floor(y / cell), k = Math.floor(z / cell), q = key(i, j, k);
      let is = known.get(q);
      if (is === undefined) known.set(q, is = find((i + 0.5) * cell, (j + 0.5) * cell, (k + 0.5) * cell));
      return is;
    };
  }

  // ---- the strands
  // raw: the file's own points and colours of one piece, kept once
  function rawOf(o) {
    if (o.userData.s3dRaw) return o.userData.s3dRaw;
    const g = o.geometry, a = g.getAttribute('instanceStart'), e = g.getAttribute('instanceEnd'), ca = g.getAttribute('instanceColorStart'), ce = g.getAttribute('instanceColorEnd');
    const n = a.count, P = new Float32Array(n * 6), C = ca && ce ? new Float32Array(n * 6) : null;
    for (let i = 0; i < n; i++) {
      P[i * 6] = a.getX(i); P[i * 6 + 1] = a.getY(i); P[i * 6 + 2] = a.getZ(i); P[i * 6 + 3] = e.getX(i); P[i * 6 + 4] = e.getY(i); P[i * 6 + 5] = e.getZ(i);
      if (C) { C[i * 6] = ca.getX(i); C[i * 6 + 1] = ca.getY(i); C[i * 6 + 2] = ca.getZ(i); C[i * 6 + 3] = ce.getX(i); C[i * 6 + 4] = ce.getY(i); C[i * 6 + 5] = ce.getZ(i); }
    }
    return o.userData.s3dRaw = {P, C};
  }
  // where each strand begins: a piece that starts where the last one ended goes on with it
  function chains(P) {
    const n = P.length / 6, out = [];
    for (let k = 0; k < n; k++) if (!k || Math.abs(P[k * 6] - P[k * 6 - 3]) > 1e-6 || Math.abs(P[k * 6 + 1] - P[k * 6 - 2]) > 1e-6 || Math.abs(P[k * 6 + 2] - P[k * 6 - 1]) > 1e-6) out.push(k);
    out.push(n);
    return out;
  }
  const lum = (a, i) => 0.2126 * a[i] + 0.7152 * a[i + 1] + 0.0722 * a[i + 2];
  // how much hair is around each place: the inner strands are darker than the outer ones, or a tail looks like one flat board.
  // Counted from the strands' points in cells, each cell with its 26 neighbours; answers f(x, y, z): 0 (air on one side: a short cut
  // is one layer of cells, never dark) to 1 (hair on all sides)
  function crowd(list) {
    const c = SET.den, cells = new Map(), key = (i, j, k) => (i + 512) * 1048576 + (j + 512) * 1024 + (k + 512);
    for (const P of list) for (let i = 0; i < P.length; i += 6) {
      const n = Math.max(1, Math.ceil(Math.hypot(P[i + 3] - P[i], P[i + 4] - P[i + 1], P[i + 5] - P[i + 2]) / c));
      for (let j = 0; j < n; j++) { const u = (j + 0.5) / n, q = key(Math.floor((P[i] + (P[i + 3] - P[i]) * u) / c), Math.floor((P[i + 1] + (P[i + 4] - P[i + 1]) * u) / c), Math.floor((P[i + 2] + (P[i + 5] - P[i + 2]) * u) / c)); cells.set(q, (cells.get(q) || 0) + 1); }
    }
    const full = new Map();
    for (const q of cells.keys()) {
      let sum = 0;
      for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) { const w = cells.get(q + i * 1048576 + j * 1024 + k); if (w) sum += Math.min(w, 6); }
      full.set(q, Math.max(0, (sum / 162 - 0.5) / 0.5));                  // (27 cells of 6 at most)
    }
    return (x, y, z) => full.get(key(Math.floor(x / c), Math.floor(y / c), Math.floor(z / c))) || 0;
  }
  // one piece's strands as curves over the skin: {P, C, W, A}; W: how loose the start and the end of each piece are (0 to 1) and how wide
  // (1: as wide as the file's strands); A: how much of the jacket's step to the front they take (0 to 1). opt: {step, ref (the brightness of
  // the whole hair), twin, crowd (above), front (overOne), clothes (how many of the layers are clothes), mm (its place in the body's space), back}
  function curves(raw, S, opt) {
    const {front, crowd: thick} = opt;                                       // (read once: worked out only when they are asked for)
    const src = raw.P, col = raw.C, at = chains(src), P = [], C = col ? [] : null, W = [], A = [], pt = new Float64Array(3);
    const move = m => { if (!m) return; const x = pt[0], y = pt[1], z = pt[2], e = m.elements; pt[0] = e[0] * x + e[4] * y + e[8] * z + e[12]; pt[1] = e[1] * x + e[5] * y + e[9] * z + e[13]; pt[2] = e[2] * x + e[6] * y + e[10] * z + e[14]; };
    let own = 0;
    if (col) { for (let i = 0; i < col.length; i += 3) own += lum(col, i); own /= col.length / 3; }
    // the pieces of one hairstyle meet half way: in the file the hair on top is three times as bright as the tail it runs into
    const piece = own > 0 && opt.ref > 0 ? Math.sqrt(opt.ref / own) : 1;
    const kx = [], ky = [], kz = [], len = [], turn = [], pair = !!opt.twin;
    const X = [], Y = [], Z = [], T = [], LX = [], LY = [], LZ = [], D = [], AH = [];
    for (let q = 0; q + 1 < at.length; q++) {
      const s0 = at[q], m = at[q + 1] - s0;
      kx.length = ky.length = kz.length = m + 1; len.length = m; turn.length = m + 1;
      for (let k = 0; k <= m; k++) { const i = k < m ? (s0 + k) * 6 : (s0 + m) * 6 - 3; pt[0] = src[i]; pt[1] = src[i + 1]; pt[2] = src[i + 2]; move(opt.mm); kx[k] = pt[0]; ky[k] = pt[1]; kz[k] = pt[2]; }
      const measure = () => {
        let sharp = 0, sum = 0;
        for (let k = 0; k < m; k++) sum += len[k] = Math.hypot(kx[k + 1] - kx[k], ky[k + 1] - ky[k], kz[k + 1] - kz[k]) || 1e-9;
        turn[0] = turn[m] = 0;
        for (let k = 1; k < m; k++) {
          const d = ((kx[k] - kx[k - 1]) * (kx[k + 1] - kx[k]) + (ky[k] - ky[k - 1]) * (ky[k + 1] - ky[k]) + (kz[k] - kz[k - 1]) * (kz[k + 1] - kz[k])) / (len[k - 1] * len[k]);
          turn[k] = Math.acos(Math.max(-1, Math.min(1, d)));
          if (turn[k] > 0.8) sharp++;
        }
        return sum / m < SET.curl ? sharp : 0;
      };
      // a curl with too few points comes as a zigzag: made a soft wave (one sharp turn, as into a tail, stays)
      for (let i = 0, sharp = measure(); i < 4 && sharp > 1; i++) {
        for (const a of [kx, ky, kz]) { let was = a[0]; for (let k = 1; k < m; k++) { const x = a[k]; a[k] = was * 0.25 + x * 0.5 + a[k + 1] * 0.25; was = x; } }
        sharp = measure();
      }
      // as many pieces as its length and its turns ask for, a short straight hair one
      let cost = 0;
      const need = k => Math.max(len[k] / opt.step, (turn[k] + turn[k + 1]) / 2 / SET.bend, 1e-6);
      for (let k = 0; k < m; k++) cost += need(k);
      const all = Math.max(1, Math.min(90, Math.round(cost))), short = !!S && opt.clothes > 0 && len.reduce((a, b) => a + b, 0) < SET.short;
      const tan = (a, k) => (k <= 0 ? (a[1] - a[0]) / len[0] : k >= m ? (a[m] - a[m - 1]) / len[m - 1] : (a[k + 1] - a[k - 1]) / (len[k] + len[k - 1]));
      const h = noise(q), want = SET.low + SET.spread * h, wide = (pair ? SET.thin : 1) * (0.8 + 0.35 * noise(q + 0.61));
      for (let twin = 0; twin < (pair ? 2 : 1); twin++) {
        const tone = 0.84 + 0.32 * noise(q + 0.37 + twin * 0.19), side = pair ? (twin ? 1 : -1) * SET.side * (0.35 + 0.65 * noise(q + 0.83)) : 0;
        for (let i = 0, k = 0, done = 0; i <= all; i++) {
          const goal = cost * i / all;
          while (k < m - 1 && done + need(k) < goal) done += need(k++);
          const u = i === all ? 1 : Math.max(0, Math.min(1, (goal - done) / need(k))), u2 = u * u, u3 = u2 * u, l = len[k];
          const a0 = 2 * u3 - 3 * u2 + 1, a1 = (u3 - 2 * u2 + u) * l, a2 = 3 * u2 - 2 * u3, a3 = (u3 - u2) * l;
          X[i] = a0 * kx[k] + a1 * tan(kx, k) + a2 * kx[k + 1] + a3 * tan(kx, k + 1);
          Y[i] = a0 * ky[k] + a1 * tan(ky, k) + a2 * ky[k + 1] + a3 * tan(ky, k + 1);
          Z[i] = a0 * kz[k] + a1 * tan(kz, k) + a2 * kz[k + 1] + a3 * tan(kz, k + 1);
          T[i] = k + u;
          if (side && S) {                                                // the two of a pair, side by side over the skin
            const dx = tan(kx, k + (u > 0.5 ? 1 : 0)), dy = tan(ky, k + (u > 0.5 ? 1 : 0)), dz = tan(kz, k + (u > 0.5 ? 1 : 0)), ox = X[i] - S.centre.x, oy = Y[i] - S.centre.y, oz = Z[i] - S.centre.z;
            const ax = dy * oz - dz * oy, ay = dz * ox - dx * oz, az = dx * oy - dy * ox, al = Math.hypot(ax, ay, az) || 1, w = side * Math.min(1, 0.3 + i / all) * Math.cos(h * 6 + 4 * i / all);
            X[i] += ax / al * w; Y[i] += ay / al * w; Z[i] += az / al * w;
          }
        }
        // a short hair (a haircut at the nape, a beard) goes in under a collar, only long hair lies on it
        let n = all;
        if (short) for (let i = 0; i <= all; i++) if (under(S, opt.clothes, X[i], Y[i], Z[i])) { n = i - 1; break; }
        if (n < 1) continue;
        // out of the skin: how far each point has to go, evened out along the strand, then what is still under it
        const most = short ? 1 : Infinity;
        if (S) {
          let run = 0, any = false, wx = 0, wy = 0, wz = 0;              // w: the last point's way out
          for (let i = 0; i <= n; i++) {
            const by = i ? Math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1], Z[i] - Z[i - 1]) : 0, own = want * Math.min(1, (run += by) / SET.root);
            const d = D[i] = over(S, X[i], Y[i], Z[i], most), lift = own - d;
            LX[i] = LY[i] = LZ[i] = 0;
            if (wx * wx + wy * wy + wz * wz > SET.deep * SET.deep) {       // 2026-12-25 the last point was deep in the chest or a jacket: from its way out on, this one may be too deep to see where out is
              const left = d >= own && d !== Infinity ? Math.max(0, 1 - by / SET.hang) : 1;
              wx *= left; wy *= left; wz *= left;
              const e = over(S, X[i] + wx, Y[i] + wy, Z[i] + wz, most);
              if (e !== Infinity) { const c = S.n, N = S.hit.N, up = e < own ? own - e : -Math.min(e - own, by * 0.5); wx += N[c] * up; wy += N[c + 1] * up; wz += N[c + 2] * up; }
              LX[i] = wx; LY[i] = wy; LZ[i] = wz; any = true;
              continue;
            }
            if (lift > 0) { const c = S.n, N = S.hit.N; LX[i] = N[c] * lift; LY[i] = N[c + 1] * lift; LZ[i] = N[c + 2] * lift; any = true; }
            wx = LX[i]; wy = LY[i]; wz = LZ[i];
          }
          if (any) {
            for (let pass = 0; pass < 2; pass++) for (const a of [LX, LY, LZ]) { let was = a[0]; for (let i = 1; i < n; i++) { const x = a[i]; a[i] = was * 0.25 + x * 0.5 + a[i + 1] * 0.25; was = x; } }
            for (let i = 0; i <= n; i++) {
              X[i] += LX[i]; Y[i] += LY[i]; Z[i] += LZ[i];
              const d = D[i] = over(S, X[i], Y[i], Z[i], most);
              if (d < SET.low * 0.5 && i) { const c = S.n, N = S.hit.N, up = SET.low - d; X[i] += N[c] * up; Y[i] += N[c + 1] * up; Z[i] += N[c + 2] * up; D[i] = SET.low; }
            }
          }
        }
        // from where it lies on a jacket to its tip, and a little before
        let first = front ? 0 : n + 1;
        while (first <= n && !front(X[first], Y[first], Z[first])) first++;
        for (let i = n; i >= 0; i--) AH[i] = first > n ? 0 : i >= first ? 1 : Math.max(0, AH[i + 1] - Math.hypot(X[i + 1] - X[i], Y[i + 1] - Y[i], Z[i + 1] - Z[i]) / 0.015);
        let free = 0, pw = 0, pr = 0, pg = 0, pb = 0, pn = 0, px = 0, py = 0, pz = 0;
        for (let i = 0; i <= n; i++) {
          if (i) free = S && D[i] < SET.touch ? 0 : free + Math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1], Z[i] - Z[i - 1]);
          const f = Math.min(1, free / SET.free), w = f * f * (3 - 2 * f), t = S ? Math.min(1, Math.max(0, D[i]) / 0.009) : 1, dark = tone * (0.68 + 0.32 * t * (2 - t)) * (thick ? 1 - SET.shade * thick(X[i], Y[i], Z[i]) : 1);
          const e = i / all, fat = wide * (e < 0.2 ? 0.45 + 2.75 * e : e > 0.6 ? 1 - 0.68 * ((e - 0.6) / 0.4) ** 1.6 : 1);
          let r = 1, g = 1, b = 1;
          if (col) {
            const k = Math.min(m - 1, Math.floor(T[i])), u = T[i] - k, c = (s0 + k) * 6;
            r = col[c] + (col[c + 3] - col[c]) * u; g = col[c + 1] + (col[c + 4] - col[c + 1]) * u; b = col[c + 2] + (col[c + 5] - col[c + 2]) * u;
            const l = 0.2126 * r + 0.7152 * g + 0.0722 * b, ev = l > 1e-5 && opt.ref > 0 ? piece * (l * piece / opt.ref) ** (SET.even - 1) : 1;
            r *= ev * dark; g *= ev * dark; b *= ev * dark;
          }
          pt[0] = X[i]; pt[1] = Y[i]; pt[2] = Z[i]; move(opt.back);
          if (i) { P.push(px, py, pz, pt[0], pt[1], pt[2]); if (C) C.push(pr, pg, pb, r, g, b); W.push(pw, w, pn, fat); A.push(AH[i - 1], AH[i]); }
          px = pt[0]; py = pt[1]; pz = pt[2]; pr = r; pg = g; pb = b; pw = w; pn = fat;
        }
      }
    }
    return {P, C, W, A};
  }
  // the same hair on the same head under the same clothes, once worked out, is kept (the last few, 48 MB at most): back from another page, a
  // jacket taken off and put on again, Undo. The key is what curves() reads: the file's points, the layers, the steps
  const KEPT = new Map(), KEEP = 48 * 1048576;
  let keptBytes = 0;
  const sizeOf = r => (r.P.length + (r.C ? r.C.length : 0) + r.W.length + r.A.length) * 4;
  function kept(rawed, S, opt, front, around) {
    rawed.mark ||= mark(rawed.P) + mark(rawed.C);
    const key = [rawed.mark, S ? S.key + S.clothes.map(r => (front.has(r) ? 'f' : '-')).join('') : 'alone', around, opt.step, opt.ref, opt.twin, opt.clothes, opt.mm ? opt.mm.elements.join() : ''].join('|');
    let r = KEPT.get(key);
    if (r) KEPT.delete(key);
    else {
      const x = curves(rawed, S, opt);
      r = {P: Float32Array.from(x.P), C: x.C && Float32Array.from(x.C), W: Float32Array.from(x.W), A: Float32Array.from(x.A)};
      keptBytes += sizeOf(r);
    }
    KEPT.set(key, r);
    while (keptBytes > KEEP && KEPT.size > 1) { const [k, old] = KEPT.entries().next().value; KEPT.delete(k); keptBytes -= sizeOf(old); }
    return r;
  }
  // skinOf false: no head under it (a picture of the hair alone); front: the ones of the clothes that are drawn nearer than they are
  function comb(THREE, v, root, skinOf = true, clothes = [], neck = [], front = new Set()) {
    const lines = [], brows = [], hair = [];
    root.traverse(o => { if (isHair(o)) hair.push(o); else if (isLine(o)) brows.push(o); });
    const count = hair.map(o => o.userData.s3dCount || (o.userData.s3dCount = chains(rawOf(o).P).length - 1)), whole = count.reduce((a, b) => a + b, 0);
    hair.forEach((o, i) => { if (count[i] < SET.few && whole > SET.few * 40) { o.userData.s3dNone = true; o.visible = false; } else lines.push(o); });   // s3dNone: not shown (stage3d.js hairParts())
    const isBeard = o => /beard/i.test(o.name || ''), far = lines.length && skinOf ? reachOf(THREE, v, lines) : 0, S = lines.length && skinOf ? skin(THREE, v, clothes, far) : null, S2 = S && neck.length && lines.some(o => !isBeard(o)) ? skin(THREE, v, [...clothes, ...neck], far) : S;
    const on = o => isBeard(o) ? S : S2, todo = lines.filter(o => o.userData.s3dComb !== (on(o) || 'alone')), all = [...lines, ...brows];
    let n = 0;
    const put = (o, r) => {
      if (!r.P.length) { o.userData.s3dNone = true; o.visible = false; return; }      // all of it is under the clothes
      const old = o.geometry, g = new old.constructor();
      g.setPositions(Float32Array.from(r.P));                               // (copies: hats and colours change them in place, the kept ones stay)
      if (r.C) g.setColors(Float32Array.from(r.C));
      if (r.W) { g.setAttribute('s3dLoose', new THREE.InstancedBufferAttribute(Float32Array.from(r.W), 4)); g.setAttribute('s3dAhead', new THREE.InstancedBufferAttribute(Float32Array.from(r.A), 2)); }
      o.geometry = g;
      old.dispose();
      Object.assign(o.userData, {s3dPos: null, s3dCol: null, s3dMore: null, s3dKept: null, s3dTone: null, s3dToneKey: ''});   // (what the hats and the colours kept was of the old points)
      n += r.P.length / 6;
    };
    // the long hairs among the brows and lashes: out, once
    for (const o of brows) {
      if (o.userData.s3dComb) continue;
      o.userData.s3dComb = 'brows';
      const raw = rawOf(o), at = chains(raw.P), keep = [];
      for (let q = 0; q + 1 < at.length; q++) { let l = 0; for (let k = at[q]; k < at[q + 1]; k++) l += Math.hypot(raw.P[k * 6 + 3] - raw.P[k * 6], raw.P[k * 6 + 4] - raw.P[k * 6 + 1], raw.P[k * 6 + 5] - raw.P[k * 6 + 2]); if (l <= SET.brow) keep.push(q); }
      if (keep.length === at.length - 1) continue;
      const part = a => { const out = []; for (const q of keep) for (let i = at[q] * 6; i < at[q + 1] * 6; i++) out.push(a[i]); return out; };
      put(o, {P: part(raw.P), C: raw.C && part(raw.C)});
    }
    if (todo.length) {
      let long = 0, strands = 0, sum = 0;
      for (const o of lines) {
        const raw = rawOf(o), P = raw.P;
        strands += chains(P).length - 1;
        for (let k = 0; k < P.length; k += 6) { const l = Math.hypot(P[k + 3] - P[k], P[k + 4] - P[k + 1], P[k + 5] - P[k + 2]); long += l; if (raw.C) sum += l * (lum(raw.C, k) + lum(raw.C, k + 3)) / 2; }
      }
      const twin = !!S && v.quality === 'hd' && strands < SET.twin, most = SET.most[v.quality] || SET.most.web, step = Math.max(SET.step, long * (twin ? 2 : 1) / most), inv = S ? v.base.root.matrixWorld.clone().invert() : null;
      let dense = null;
      const aroundKey = lines.map(o => { const x = rawOf(o); return x.mark ||= mark(x.P) + mark(x.C); }).join('');
      for (const o of todo) {
        let mm = null, back = null;
        if (inv) { o.updateWorldMatrix(true, false); const m = inv.clone().multiply(o.matrixWorld); if (m.elements.some((x, i) => Math.abs(x - (i % 5 ? 0 : 1)) > 1e-7)) { mm = m; back = m.clone().invert(); } }
        const T = on(o);
        o.userData.s3dNone = false;
        const opt = {step, ref: long > 0 ? sum / long : 0, twin, clothes: clothes.length, mm, back, get crowd() { return dense ||= crowd(lines.map(x => rawOf(x).P)); }, get front() { if (T && T.front === undefined) T.front = overOne(T, front); return T && T.front; }};
        put(o, kept(rawOf(o), T, opt, front, aroundKey));
        o.userData.s3dComb = on(o) || 'alone';
      }
    }
    for (const o of all) thin(o);
    return n;
  }
  // a strand thinner than a pixel breaks into dashes: never drawn thinner than that (a brow or a lash: at most 1.4 times its own width,
  // or the eyes get dolls' lashes). m.userData.s3dPx: the size of a pixel at the hair, for the shader below
  function thin(o) {
    const m = o.material;
    if (!m || m.userData.s3dWide || !m.worldUnits) return;
    m.userData.s3dWide = m.linewidth; m.userData.s3dPx = {value: 0};
    const was = o.onBeforeRender, at = {x: 0, y: 0, z: 0}, brow = isBrow(o);
    if (brow) m.alphaToCoverage = true;          // soft edges where the picture has them; the hair's own shader has the edges of its ribbons
    o.onBeforeRender = function (r, scene, camera, ...a) {
      was.call(this, r, scene, camera, ...a);
      const b = this.geometry.boundingSphere, e = this.matrixWorld.elements, c = b ? b.center : at, p = camera.matrixWorld.elements, own = m.userData.s3dWide;
      const x = e[0] * c.x + e[4] * c.y + e[8] * c.z + e[12] - p[12], y = e[1] * c.x + e[5] * c.y + e[9] * c.z + e[13] - p[13], z = e[2] * c.x + e[6] * c.y + e[10] * c.z + e[14] - p[14];
      const px = m.userData.s3dPx.value = 2 * Math.hypot(x, y, z) / (camera.projectionMatrix.elements[5] * Math.max(1, r.domElement.height));
      if (brow) m.linewidth = Math.min(own * 1.4, Math.max(own, px));
    };
  }

  // ---- the light on it, and the sway
  const VERT = `
uniform float s3dTwist, s3dPx, s3dFront; uniform vec3 s3dMid; attribute vec4 s3dLoose; attribute vec2 s3dAhead; varying float vS3dWide;
vec3 s3dSwing( vec3 p, float w ) { float a = s3dTwist * w, c = cos( a ), s = sin( a ); vec3 q = p - s3dMid; return s3dMid + vec3( c * q.x + s * q.z, q.y + abs( a ) * 0.12 * w * length( q.xz ), c * q.z - s * q.x ); }
void main() {
 vS3dWide = max( position.y < 0.5 ? s3dLoose.z : s3dLoose.w, 0.9 * s3dPx / linewidth );`;
  const FRAG = `
uniform vec3 s3dMid, s3dKey, s3dKeyC, s3dRim, s3dRimC, s3dAll; uniform float s3dPx; varying float vS3dWide;
vec3 s3dLit( vec3 base ) {
  vec3 T = normalize( worldEnd - worldStart ), V = normalize( - worldPos.xyz ), N = worldPos.xyz - ( viewMatrix * vec4( s3dMid, 1.0 ) ).xyz;
  N = normalize( N - T * dot( N, T ) + 1e-5 );
  vec3 K = normalize( ( viewMatrix * vec4( s3dKey, 0.0 ) ).xyz ), R = normalize( ( viewMatrix * vec4( s3dRim, 0.0 ) ).xyz );
  float tk = dot( T, K ), tr = dot( T, R ), th = dot( T, normalize( K + V ) ), tq = dot( T, normalize( R + V ) );
  float ck = clamp( 0.35 + 0.65 * dot( N, K ), 0.0, 1.0 ), cr = clamp( 0.1 + 0.9 * dot( N, R ), 0.0, 1.0 );
  float dk = sqrt( max( 0.0, 1.0 - tk * tk ) ) * ck, dr = sqrt( max( 0.0, 1.0 - tr * tr ) ) * cr;
  float sh = sqrt( max( 0.0, 1.0 - th * th ) ), sq = sqrt( max( 0.0, 1.0 - tq * tq ) );
  vec3 shine = s3dKeyC * ck * ( 0.03 * pow( sh, 90.0 ) + ( base + 0.012 ) * 0.75 * pow( sh, 20.0 ) ) + s3dRimC * cr * ( base + 0.015 ) * 0.8 * pow( sq, 18.0 );
  return base * ( s3dAll + s3dKeyC * dk + s3dRimC * dr ) + shine;
}
void main() {`;
  const swap = (text, from, to) => { if (!text.includes(from)) throw new Error('hair shader: ' + from.slice(0, 40)); return text.replace(from, to); };
  function light(THREE, v, root) {
    root.traverse(o => {
      if (!isHair(o) || !o.geometry.getAttribute('s3dLoose')) return;
      const m = o.material;
      if (!m || m.userData.s3dHair || !m.worldUnits) return;
      const U = m.userData.s3dHair = {s3dMid: {value: new THREE.Vector3()}, s3dKey: {value: new THREE.Vector3(1, 2, 2)}, s3dKeyC: {value: new THREE.Color()}, s3dRim: {value: new THREE.Vector3(-1, 1, -2)}, s3dRimC: {value: new THREE.Color()}, s3dAll: {value: new THREE.Color()}, s3dTwist: {value: 0}, s3dFront: {value: 0}, s3dPx: m.userData.s3dPx || {value: 0}};
      m.onBeforeCompile = sh => {
        Object.assign(sh.uniforms, U);
        sh.vertexShader = swap(swap(swap(swap(swap(sh.vertexShader, 'void main() {', VERT), 'gl_Position = clip;', 'clip.z -= s3dFront * ( position.y < 0.5 ? s3dAhead.x : s3dAhead.y ) * clip.w;\n gl_Position = clip;'), 'float hw = linewidth * 0.5;', 'float hw = linewidth * 0.5 * vS3dWide;'), 'modelViewMatrix * vec4( instanceStart, 1.0 )', 'modelViewMatrix * vec4( s3dSwing( instanceStart, s3dLoose.x ), 1.0 )'),
          'modelViewMatrix * vec4( instanceEnd, 1.0 )', 'modelViewMatrix * vec4( s3dSwing( instanceEnd, s3dLoose.y ), 1.0 )');
        sh.fragmentShader = swap(swap(swap(swap(sh.fragmentShader, 'void main() {', FRAG), 'float norm = len / linewidth;', 'float norm = len / ( linewidth * vS3dWide );'),
          'if ( norm > 0.5 ) {', 'if ( norm > 0.5 + s3dPx / ( linewidth * vS3dWide ) ) {'), '#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb = s3dLit( diffuseColor.rgb );');
      };
      m.customProgramCacheKey = () => 's3d-hair-5';
      m.needsUpdate = true;
      const was = o.onBeforeRender;
      o.onBeforeRender = function (...a) { was.apply(this, a); lamps(v, U); };
    });
  }
  // the stage's lamps as they are now (studio, soft, neon), so the hair always matches the face
  function lamps(v, U) {
    const S = v.base && v.base.root.userData.s3dSkin, k = v.key, r = v.rim, f = v.fill, on = x => (x && x.visible !== false ? x.intensity : 0);
    if (S) U.s3dMid.value.copy(S.centre).applyMatrix4(v.base.root.matrixWorld); else U.s3dMid.value.set(0, 0.62, 0);
    U.s3dKey.value.copy(k.position).sub(k.target ? k.target.position : U.s3dMid.value).normalize();
    U.s3dKeyC.value.copy(k.color).multiplyScalar(on(k) / 2.2 * 0.95);
    U.s3dRim.value.copy(r.position).normalize();
    U.s3dRimC.value.copy(r.color).multiplyScalar(on(r) / 1.4 * 0.75);
    U.s3dAll.value.set(1, 1, 1).multiplyScalar(0.42 * (v.scene.environmentIntensity ?? 1));
    if (f && on(f)) U.s3dAll.value.add(f.color.clone().multiplyScalar(on(f) * 0.18));
    U.s3dTwist.value = v.s3dSway ? v.s3dSway.x : 0;
    U.s3dFront.value = v.s3dFront || 0;            // (stage3d.js sink(): how much nearer the jackets are drawn)
  }
  // the loose hair as a spring: turned by angle (radians), it stays behind and swings back. x: how far behind now, at most 0.6
  function turned(v, angle, now) {
    const s = v.s3dSway || (v.s3dSway = {x: 0, v: 0, at: 0}), dt = Math.min(0.05, Math.max(0.001, (now - (s.at || now - 16)) / 1000));
    s.at = now;
    s.x = Math.max(-0.6, Math.min(0.6, s.x + angle * 0.55));
    for (let i = 0, h = dt / 2; i < 2; i++) { s.v += (-90 * s.x - 9 * s.v) * h; s.x += s.v * h; }
    if (Math.abs(s.x) < 0.0008 && Math.abs(s.v) < 0.006) { s.x = s.v = 0; s.at = 0; return false; }
    return true;
  }

  // ---- 2026-12-23 the small face pictures in the hair colour the game gives (seen live: Mandy's card with black hair, the figure beside
  // it blonde). Save Garage's pictures (thumbs/npc) are drawn with the hair files' default colour: nearly black for the story people,
  // white for the people without a name (engine/stage3d.py tones). px: the RGBA bytes of one picture, w x h, changed in place. tones: the
  // look's {hair, beard} as [root '#rrggbb', tip or null] or null; man: Jason's pictures (bare shoulders; a beard is possible; the women
  // wear a white shirt from y 224 of 256 on). The hair is what grows inwards from the outline of the upper head and is nearly black, or
  // white without a colour cast, against this face's own skin; what lies apart from it (eyes, mouth, the shirt) stays. A picture whose
  // hair is near the wanted colour already, and a bald head, stay as they are. Answers how many pixels it coloured
  const PIC = {side: 256, eyes: 134, brows: [112, 131], beardTop: 158, ear: 168, shirt: 224, near: 42, least: 90};
  const rgbOf = x => (/^#[0-9a-f]{6}$/i.test(x || '') ? [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16)) : null);
  const lumOf = (r, g, b) => 0.299 * r + 0.587 * g + 0.114 * b;
  function face(px, w, h, tones, man) {
    const hairT = tones && Array.isArray(tones.hair) ? tones.hair : null, ownBeard = !!(man && tones && Array.isArray(tones.beard)), beardT = ownBeard ? tones.beard : man ? hairT : null;
    const N = w * h, f = w / PIC.side; if (!(hairT || beardT) || !(w > 31) || px.length !== N * 4) return 0;
    const lum = new Float32Array(N), cast = new Float32Array(N), solid = new Uint8Array(N);
    let top = -1;
    for (let i = 0; i < N; i++) {
      const r = px[i * 4], g = px[i * 4 + 1], b = px[i * 4 + 2];
      lum[i] = lumOf(r, g, b); cast[i] = Math.max(r, g, b) - Math.min(r, g, b); solid[i] = px[i * 4 + 3] > 40 ? 1 : 0;
      if (top < 0 && solid[i]) top = i / w | 0;
    }
    if (top < 0) return 0;
    const mid = L => { L.sort((x, y) => x - y); return L.length ? L[L.length >> 1] : 0; };
    // this face's skin: the middle of the face (nose and cheeks)
    const at = [[], [], []];
    for (let y = Math.round(138 * f); y < 182 * f; y++) for (let x = Math.round(76 * f); x < 150 * f; x++) {
      const i = y * w + x; if (solid[i] && cast[i] > 14 && lum[i] > 18) for (let c = 0; c < 3; c++) at[c].push(px[i * 4 + c]);
    }
    if (at[0].length < 200 * f * f) return 0;
    const S = at.map(mid), sl = lumOf(...S), sc = Math.max(...S) - Math.min(...S), dark = Math.min(78, sl * 0.52);
    // (dark skin: its own shade under the chin is nearly as dark as hair, so there only what is much darker counts)
    const low = i => { const x = i % w, y = i / w | 0; return x > 70 * f && x < 160 * f && y > 100 * f; };
    const is = [i => solid[i] && lum[i] < dark && cast[i] < Math.max(26, lum[i] * 0.75) && (sl > 112 || lum[i] < sl * 0.3 || !low(i)), i => solid[i] && (man || i < PIC.shirt * f * w)
      && (cast[i] < Math.min(24, sc * 0.55) && lum[i] > Math.max(128, sl * 0.86) || cast[i] < Math.min(14, sc * 0.36) && lum[i] > Math.max(110, sl * 0.66))];
    // 0: nearly black hair, 1: white hair; the bigger one that grows in from the outline of the upper head
    const grow = kind => {
      const m = new Uint8Array(N), todo = [];
      const seed = i => { if (!m[i] && is[kind](i)) { m[i] = 1; todo.push(i); } };
      for (let x = 0; x < w; x++) { let y = 0; while (y < h && !solid[y * w + x]) y++; if (y < (x < 90 * f ? 104 : 150) * f) for (let k = 0; k < 5 * f && y + k < h; k++) seed((y + k) * w + x); }
      for (let y = top; y < 150 * f; y++) { let x = w - 1; while (x >= 0 && !solid[y * w + x]) x--; for (let k = 0; k < 5 * f && x - k >= 0; k++) seed(y * w + x - k); }
      let n = todo.length;
      while (todo.length) {
        const i = todo.pop(), x = i % w, y = i / w | 0;
        for (let dy = -1; dy < 2; dy++) for (let dx = -1; dx < 2; dx++) {
          const u = x + dx, v = y + dy, j = v * w + u;
          if (u >= 0 && v >= 0 && u < w && v < h && !m[j] && is[kind](j)) { m[j] = 1; todo.push(j); n++; }
        }
      }
      return {m, n};
    };
    const two = [grow(0), grow(1)], kind = two[1].n > two[0].n ? 1 : 0, m = two[kind].m;
    // white hair is really white in good part: grey-blue ink on a face (Terro) and the light on a pale forehead are not
    const white = L => { let n = 0; for (const i of L) if (lum[i] > 204 && cast[i] < 13) n++; return n >= L.length * 0.3; };
    if (kind) { const L = []; for (let i = 0; i < N; i++) if (m[i]) L.push(i); if (!white(L)) return 0; }
    // the loose rest of the same kind: a beard (Jason's pictures, the lower half of the face before the ear), white brows, strands over the face
    const seen = Uint8Array.from(m), part = new Uint8Array(N);       // part: 1 hair, 2 beard, 3 brows
    const face0 = i => { const x = i % w, y = i / w | 0; return x < PIC.ear * f && y > PIC.beardTop * f; };
    let hairN = 0, beardN = 0;
    // a beard: known by its own colour, or white in the file (then it takes the hair's, as on the figure); a dark one without a known colour is as it is
    const beards = beardT && (kind || ownBeard);
    for (let i = 0; i < N; i++) if (m[i]) { part[i] = beards && face0(i) ? 2 : 1; if (part[i] === 1) hairN++; else beardN++; }
    // hair that is only a patch (a shaved head's shade, a pale forehead's light) is not hair: less than a third of the top of the head
    let topAll = 0, topHair = 0;
    for (let y = top; y < top + 40 * f; y++) for (let x = 0; x < w; x++) { const i = y * w + x; if (solid[i]) { topAll++; if (m[i]) topHair++; } }
    const patchy = topHair < topAll * (kind ? sl > 185 ? 0.3 : 0.04 : sl < 120 ? 0.34 : 0.2);
    for (let i = 0; i < N; i++) {
      if (seen[i] || !is[kind](i)) continue;
      const L = [i], todo = [i]; seen[i] = 1; let y0 = h, y1 = 0, x1 = 0, xm = 0;
      while (todo.length) {
        const j = todo.pop(), x = j % w, y = j / w | 0; y0 = Math.min(y0, y); y1 = Math.max(y1, y); x1 = Math.max(x1, x); xm += x;
        for (let dy = -1; dy < 2; dy++) for (let dx = -1; dx < 2; dx++) { const u = x + dx, v = y + dy, k = v * w + u; if (u >= 0 && v >= 0 && u < w && v < h && !seen[k] && is[kind](k)) { seen[k] = 1; todo.push(k); L.push(k); } }
      }
      if (kind && !white(L)) continue;
      const inBeard = beards && kind && y0 > PIC.beardTop * f && xm / L.length < PIC.ear * f && L.length > 3 * f * f;
      const brow = kind && y0 >= PIC.brows[0] * f && y1 <= PIC.brows[1] * f && x1 < PIC.ear * f;
      const high = y1 < PIC.brows[0] * f && L.length > 2 || kind && xm / L.length > PIC.ear * f && L.length > 5;      // (behind the ear: a ponytail)
      if (inBeard) { for (const j of L) part[j] = 2; beardN += L.length; } else if (brow) for (const j of L) part[j] = 3; else if (high) { for (const j of L) part[j] = 1; hairN += L.length; }
    }
    // the hair as it is drawn, and the wanted colour: only where the two are clearly apart
    const own = p => { const L = [[], [], []]; for (let i = 0; i < N; i += 2) if (part[i] === p) for (let c = 0; c < 3; c++) L[c].push(px[i * 4 + c]); return L[0].length ? L.map(mid) : null; };
    const apart = (a, b) => Math.abs(lumOf(...a) - lumOf(...b)) + 0.35 * (Math.abs(a[0] - a[2] - b[0] + b[2]));
    const plan = [null, null, null, null], put = (p, T, n) => { const a = rgbOf(T && T[0]), b = rgbOf(T && T[1]) || a, H = n >= PIC.least * f * f && a ? own(p) : null; if (H && apart(H, a) > PIC.near) plan[p] = {a, b, H}; };
    // (nearly black: strands in front of the shoulders beside a bare chin are the hair, not a beard)
    let chin = 0, chinAll = 0; if (!kind && beardN) for (let y = Math.round(196 * f); y < 218 * f; y++) for (let x = Math.round(84 * f); x < 130 * f; x++) { chinAll++; if (part[y * w + x] === 2) chin++; }
    if (beardN && (beardN < PIC.least * f * f || !kind && chin < chinAll * 0.35)) { for (let i = 0; i < N; i++) if (part[i] === 2) part[i] = 1; hairN += beardN; beardN = 0; }        // (sideburns)
    if (!patchy) put(1, hairT, hairN);
    // a nearly black beard takes its colour only where it is drawn full (a thin one would be coloured in patches), never on dark skin
    let shade = 0; if (!kind && beardN && sl > 95) for (let i = 0; i < N; i++) if (solid[i] && face0(i) && lum[i] < sl * 0.7) shade++;
    if (kind || beardN > shade * 0.7 && sl > 95 && !patchy) put(2, beardT, beardN);
    if (kind && hairT && (plan[1] || hairN < PIC.least * f * f && lumOf(...rgbOf(hairT[0]) || [255, 255, 255]) < 150)) { const a = rgbOf(hairT[0]); if (a) plan[3] = {a: a.map(c => c * 0.6), b: a.map(c => c * 0.6), H: [235, 235, 235]}; }
    if (!plan.some(Boolean)) return 0;
    // the light of the strands: their own small differences, stretched
    const say = p => { const L = []; for (let i = 0; i < N; i++) if (part[i] === p) L.push(lum[i]); L.sort((x, y) => x - y); return L.length ? [L[L.length * 0.06 | 0], L[L.length * 0.94 | 0]] : [0, 1]; };
    const span = plan.map((q, p) => (q ? say(p) : null)), from = Uint8ClampedArray.from(px);
    let done = 0;
    for (let i = 0; i < N; i++) {
      if (!px[i * 4 + 3]) continue;
      const x = i % w, y = i / w | 0; let p = part[i], k = 1;
      if (!p) {                                          // the soft edge: how much of a strand lies in the pixel, between the skin and the drawn hair
        for (let r = 1; r < 3 && !p; r++) for (let dy = -r; dy <= r && !p; dy++) for (let dx = -r; dx <= r && !p; dx++) { const u = x + dx, v = y + dy; if (u >= 0 && v >= 0 && u < w && v < h && plan[part[v * w + u]]) p = part[v * w + u]; }
        if (!p) continue;
        const H = plan[p].H, d = [H[0] - S[0], H[1] - S[1], H[2] - S[2]], q = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
        k = q ? Math.max(0, Math.min(1, ((from[i * 4] - S[0]) * d[0] + (from[i * 4 + 1] - S[1]) * d[1] + (from[i * 4 + 2] - S[2]) * d[2]) / q)) : 0;
        if (!solid[i]) k = 1;
      }
      const P = plan[p]; if (!P || !(k > 0.02)) continue;
      const [lo, hi] = span[p], s = Math.max(0, Math.min(1, (lum[i] - lo) / Math.max(kind ? 30 : 8, hi - lo))), t = Math.max(0, Math.min(1, (y - top) / (140 * f)));
      const light = 0.74 + 0.36 * s;
      for (let c = 0; c < 3; c++) {
        const own1 = from[i * 4 + c], base = k >= 1 ? 0 : (own1 - P.H[c] * k) / Math.max(0.05, 1 - k), rest = Math.max(0, Math.min(255, k >= 1 ? 0 : 0.5 * base + 0.5 * S[c]));
        px[i * 4 + c] = Math.round((P.a[c] + (P.b[c] - P.a[c]) * t) * light * k + rest * (1 - k));
      }
      done++;
    }
    return done;
  }

  window.Stage3DHair = Object.freeze({comb, light, turned, skin, over, curves, chains, face, SET});
})();
