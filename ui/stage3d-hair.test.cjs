'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// Page test of the hair on the 3D figure and of hair under hats (ui/stage3d-hair.js and hats() in ui/stage3d-fit.js, 2.2.0; the owner,
// 2026-12-22: "her hair, why is it missing", "we don't see any skin", "someone wearing a hat"): node ui/stage3d-hair.test.cjs
// The real files with the real three.js of ui/vendor and its fat lines, on a made-up head: a ball of 10 cm with the head bone where the
// game's files have it, strands as those files have them (few points, a ponytail as a part of its own whose strands begin at one place)
// and hats cut out of balls. No browser, WebGL, network or packages.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {pathToFileURL} = require('node:url');
const here = __dirname, read = f => fs.readFileSync(path.join(here, f), 'utf8');
let ok = 0, bad = 0;
const check = (x, what, more) => { if (x) ok++; else { bad++; console.log('  FAIL', what, more === undefined ? '' : JSON.stringify(more)); } };

(async () => {
  const three = pathToFileURL(path.join(here, 'vendor', 'three', 'build', 'three.module.min.js')).href, THREE = await import(three);
  const addon = f => import('data:text/javascript,' + encodeURIComponent(read('vendor/three/examples/jsm/lines/' + f).replace(/from\s+(['"])three\1/g, `from '${three}'`)));
  const {LineSegmentsGeometry} = await addon('LineSegmentsGeometry.js'), {LineMaterial} = await addon('LineMaterial.js');
  const box = {console, Math, Map, Set, Float32Array, Float64Array, Int32Array, Uint8Array, Uint8ClampedArray, Uint16Array, Uint32Array, Infinity}; box.window = box;
  vm.createContext(box);
  for (const f of ['stage3d-fit.js', 'stage3d-hair.js']) new vm.Script(read(f), {filename: f}).runInContext(box);
  const F = box.Stage3DFit, H = box.Stage3DHair, R = 0.1, RAD = Math.PI / 180;

  // ---- the made-up figure
  // a direction as the hats count it: az 0 straight behind the head, 180 the face; el -90 down, 90 up
  const dir = (az, el) => new THREE.Vector3(Math.sin(az * RAD) * Math.cos(el * RAD), Math.sin(el * RAD), -Math.cos(az * RAD) * Math.cos(el * RAD));
  const where = p => { const d = p.length() || 1e-9; return {d, el: Math.asin(p.y / d) / RAD, az: Math.atan2(p.x, -p.z) / RAD}; };
  // a ball, or what keep(az, el) leaves of it; two: with an inner side 4 mm deeper (a real hat has both)
  const ball = (r, keep = null, two = false) => {
    const one = (q, inner) => {
      const g = new THREE.SphereGeometry(q, 120, 80), at = g.getAttribute('position'), all = g.index.array, out = [], m = new THREE.Vector3(), p = new THREE.Vector3();
      for (let t = 0; t < all.length; t += 3) {
        m.set(0, 0, 0);
        for (let i = 0; i < 3; i++) m.add(p.fromBufferAttribute(at, all[t + i]));
        const w = where(m);
        if (!keep || keep(w.az, w.el)) out.push(...(inner ? [all[t], all[t + 2], all[t + 1]] : [all[t], all[t + 1], all[t + 2]]));
      }
      g.setIndex(out);
      if (inner) { const n = g.getAttribute('normal'); for (let i = 0; i < n.array.length; i++) n.array[i] = -n.array[i]; }
      return new THREE.Mesh(g, new THREE.MeshBasicMaterial());
    };
    const root = new THREE.Group();
    root.add(one(r, false));
    if (two) root.add(one(r - 0.004, true));
    return root;
  };
  const figure = (quality = 'web') => {
    const root = new THREE.Group(), head = new THREE.Bone();
    head.name = 'SKEL_Head'; head.position.set(0, -0.07, -0.015);         // the middle of the head is 7 cm over the bone and 1.5 cm before it
    root.add(head, ball(R).children[0]);
    return {base: {root, bones: new Map([['SKEL_Head', head]]), rest: new Map(), pose: 'rest'}, slots: new Map(), quality};
  };
  // strands: lists of points; as the viewer has them (fat lines, a piece from each point to the next)
  const strands = (name, list, col = 0.05) => {
    const P = [], C = [];
    for (const s of list) for (let i = 0; i + 1 < s.length; i++) { P.push(...s[i].toArray(), ...s[i + 1].toArray()); for (let k = 0; k < 6; k++) C.push(col); }
    const g = new LineSegmentsGeometry(); g.setPositions(P); g.setColors(C);
    const o = new THREE.Mesh(g, new LineMaterial({worldUnits: true, linewidth: 0.0011, vertexColors: true}));
    o.isLineSegments2 = true; o.name = name;
    return o;
  };
  const wear = (v, k, ...kids) => { const root = new THREE.Group(); root.add(...kids); v.base.root.add(root); v.slots.set(k, {root}); return root; };
  const points = (o, attr = null) => {                                    // the points as they are drawn: [{p, d, az, el, more}]
    const g = o.geometry, a = g.getAttribute('instanceStart'), d = a.data, n = Math.min(d.array.length / d.stride, g.instanceCount), x = attr && g.getAttribute(attr), out = [];
    for (let i = 0; i < n; i++) for (const [e, off] of [[0, a.offset], [1, g.getAttribute('instanceEnd').offset]]) {
      const p = new THREE.Vector3().fromArray(d.array, i * d.stride + off);
      out.push(Object.assign({p, i, e, more: x ? x.array[i * x.itemSize + e] : 0}, where(p)));
    }
    return out;
  };
  // and along the pieces between them, not at their ends only
  const along = (o, n = 8) => { const a = points(o), out = []; for (let i = 0; i < a.length; i += 2) for (let k = 0; k <= n; k++) { const p = a[i].p.clone().lerp(a[i + 1].p, k / n); out.push(Object.assign({p, i: a[i].i}, where(p))); } return out; };
  const copy = o => Float32Array.from(o.geometry.getAttribute('instanceStart').data.array), same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
  // loose hair: from the skin 3 cm out and a little down, all over the head but the face
  const loose = (n = 700, long = 0.03) => Array.from({length: n}, (_, i) => {
    const el = Math.asin(1 - 1.55 * (i + 0.5) / n) / RAD, az = i * 137.508 % 360;
    if (Math.abs(az - 180) < 55 && el < 25) return null;
    const a = dir(az, el).multiplyScalar(R), out = dir(az, el).multiplyScalar(long);
    return [a, a.clone().addScaledVector(out, 0.5), a.clone().add(out).add(new THREE.Vector3(0, -0.01, 0))];
  }).filter(Boolean);
  // a ponytail: its strands begin within half a centimetre at the back of the head, go out and hang down
  const tail = (n = 140, at = dir(0, 32).multiplyScalar(R)) => Array.from({length: n}, (_, i) => {
    const u = new THREE.Vector3(Math.sin(i * 2.4), Math.cos(i * 2.4), 0).multiplyScalar(0.005 * Math.sqrt((i + 0.5) / n)), a = at.clone().add(u), w = u.clone().multiplyScalar(2);
    return [a, a.clone().add(new THREE.Vector3(0, 0.012, -0.03)).add(w), a.clone().add(new THREE.Vector3(0, -0.03, -0.055)).add(w), a.clone().add(new THREE.Vector3(0, -0.1, -0.055)).add(w), a.clone().add(new THREE.Vector3(0, -0.2, -0.05)).add(w)];
  });
  const CENTRE = new THREE.Vector3();
  const hats = (v, o = {}) => F.hats(THREE, v, Object.assign({hats: [], hoods: [], faces: [], beards: new Set(), hair: [], centre: F.headCentre(THREE, v)}, o));

  // ---- 1. what stands around the head, seen from its middle
  {
    const v = figure(), c = F.headCentre(THREE, v);
    check(c.distanceTo(CENTRE) < 1e-9, 'headCentre: 7 cm over the head bone and 1.5 cm before it', c.toArray());
    const T = [], m = ball(0.12).children[0], at = m.geometry.getAttribute('position');
    for (const i of m.geometry.index.array) T.push(at.getX(i), at.getY(i), at.getZ(i));
    const seen = new Float32Array(F.HAT.az * F.HAT.el);
    let inwards = 0;
    F._rays(T, (k, d, out) => { seen[k] = d; if (!out) inwards++; });
    check(seen.every(d => Math.abs(d - 0.12) < 2e-4) && !inwards, 'rays: every direction around a closed ball is hit, straight up and straight down too, at its distance', [seen.filter(d => !d).length, inwards]);
    check(F._bin(1e-9, 0, -1) % F.HAT.az === F.HAT.az - 1 && F._bin(-1e-9, 0, -1) % F.HAT.az === 0 && Math.floor(F._bin(0, 1, 0) / F.HAT.az) === F.HAT.el - 1 && Math.floor(F._bin(0, -1, 0) / F.HAT.az) === 0, 'bin: azimuth 0 is straight behind, the rows go from down to up');
  }

  // ---- 2. a cap with its hole at the back: the hair stays under it, shows in the hole, and the ponytail comes out there
  const CAP = (az, el) => el > (Math.abs(az) > 90 ? 12 : -18) && !(Math.abs(az) < 20 && el > -8 && el < 14);
  {
    const v = figure(), hair = strands('hair_0', loose()), pony = strands('hair_1', tail()), root = wear(v, 'hair', hair, pony), cap = wear(v, 'cap', ball(0.116, CAP, true));
    const was = [copy(hair), copy(pony)], n = hats(v, {hats: [cap], hair: [root]}), A = points(hair), over = A.filter(x => CAP(x.az, x.el) && x.d > (CAP(x.az * 1.2, x.el) && CAP(x.az * 0.8, x.el) && CAP(x.az, x.el + 3) && CAP(x.az, x.el - 3) ? 0.112 : 0.1155));
    check(n > 0 && was[0].some((x, i) => x !== copy(hair)[i]) && !over.length, 'a cap: no strand stands out of it (nor into its cloth, but for the edge of the hole)', [n, over.length, over[0]]);
    check(hair.geometry.instanceCount === was[0].length / 6 && pony.geometry.instanceCount === was[1].length / 6, 'a cap: no strand is taken away (bare skin was seen in its hole and under its rim)');
    const hole = A.filter(x => Math.abs(x.az) < 17 && x.el > -5 && x.el < 11);
    check(hole.length > 10 && hole.every(x => x.d < 0.1185) && Math.max(...hole.map(x => x.d)) > R + 0.004, 'the hole at the back: the hair shows in it and does not bulge out of it', [hole.length, Math.max(...hole.map(x => x.d))]);
    const low = A.filter(x => Math.abs(x.az) < 60 && x.el < -35), before = strands('x', loose()), B = points(before).filter(x => Math.abs(x.az) < 60 && x.el < -35);
    check(low.length === B.length && low.every((x, i) => x.p.distanceTo(B[i].p) < 0.009), 'farther below the rim the hair is as without a hat', [low.length, B.length]);
    const T = points(pony), tie = T.filter(x => !x.e).map(x => x).filter(x => x.i % 4 === 0), out = T.filter(x => !(x.i % 4 === 0 && !x.e));
    check(tie.every(x => Math.abs(x.az) < 20 && x.el > -8 && x.el < 16), 'the ponytail comes out of the hole: all its strands begin in it', tie.slice(0, 3).map(x => [x.az, x.el, x.d]));
    check(out.every(x => x.d > 0.116 || !CAP(x.az, x.el)), 'and none of it runs through the cap', out.filter(x => x.d <= 0.116 && CAP(x.az, x.el)).length);
    const shape = (a, b) => { const x = new THREE.Vector3(a[0] - b[0], a[1] - b[1], a[2] - b[2]); for (let i = 0; i < a.length; i += 3) if (Math.abs(a[i] - b[i] - x.x) + Math.abs(a[i + 1] - b[i + 1] - x.y) + Math.abs(a[i + 2] - b[i + 2] - x.z) > 1e-6) return false; return true; };
    check(shape(copy(pony), was[1]), 'as one, not strand by strand');
    hats(v, {hats: [], hair: [root]});
    check(same(copy(hair), was[0]) && same(copy(pony), was[1]) && hair.geometry.instanceCount === Infinity, 'the cap taken off: every strand is where it was');
    // the same cap without a hole: out from under the rim at the neck
    const plain = (az, el) => el > (Math.abs(az) > 90 ? 12 : -18);
    v.slots.delete('cap'); v.base.root.remove(cap);
    const hat = wear(v, 'hat', ball(0.116, plain, true));
    hats(v, {hats: [hat], hair: [root]});
    const P = points(pony), first = P.filter(x => !x.e && x.i % 4 === 0), through = P.filter(x => plain(x.az, x.el) && x.d > 0.1125 && x.d < 0.1165);
    check(first.every(x => x.el < -5 && x.el > -40 && Math.abs(x.az) < 12 && x.d < 0.112) && !through.length, 'a hat without a hole: the ponytail begins under its rim at the neck, and none of it runs through the hat', [first[0], through.length]);
    // over a neck and clothes (as the stage has them) it hangs down there instead of standing out like a fan; a bun keeps its shape
    const neck = p => { const r = Math.hypot(p.x, p.z), k = p.y < -0.07 ? 0.062 : 0; if (r < k) { p.x *= k / r; p.z *= k / r; } }, lie = {push: neck, front: () => false};
    hats(v, {hats: [hat], hair: [root], lie});
    const D = points(pony), ends = D.filter(x => x.e && x.i % 4 === 3), down = D.filter(x => x.p.y < -0.1);
    check(along(pony).filter(x => plain(x.az, x.el - 3) && x.d > 0.1155).length === 0 && ends.length === 140 && ends.every(x => x.p.y < -0.14 && Math.hypot(x.p.x, x.p.z) < 0.12), 'over the neck the ponytail hangs down', [ends[0], ends.filter(x => x.p.y >= -0.14).length]);
    check(down.length > 100 && down.every(x => Math.hypot(x.p.x, x.p.z) > 0.0615), 'and lies on the neck, not in it', down.length && Math.min(...down.map(x => Math.hypot(x.p.x, x.p.z))));
    const b = figure(), bun = strands('hair_1', tail().map(s => s.slice(0, 3).map(p => p.clone().sub(s[0]).multiplyScalar(0.7).add(s[0])))), r3 = wear(b, 'hair', bun), before3 = copy(bun);
    hats(b, {hats: [wear(b, 'hat', ball(0.116, plain, true))], hair: [r3], lie});
    const B3 = along(bun);
    check(!shape(copy(bun), before3) && bun.geometry.instanceCount === before3.length / 6 && !B3.some(x => plain(x.az, x.el) && plain(x.az, x.el - 3) && x.d > 0.1125) && B3.every(x => x.p.y > -0.075),
      'a bun goes under the rim at the neck as it is, without hanging down, and none of it stands out of the hat', [B3.filter(x => plain(x.az, x.el) && x.d > 0.1125).length, Math.min(...B3.map(x => x.p.y))]);
  }

  // ---- 3. a band around the head (a visor, the strap of a mask): the loose hair goes under it, the ponytail hangs over it as a whole
  {
    const BAND = (az, el) => el > -12 && el < 4, v = figure(), hair = strands('hair_0', loose()), pony = strands('hair_1', tail()), root = wear(v, 'hair', hair, pony), band = wear(v, 'band', ball(0.114, BAND, true));
    const top = points(strands('x', loose())).filter(x => x.el > 50);
    hats(v, {hats: [band], hair: [root]});
    const under = points(hair).filter(x => BAND(x.az, x.el)), T = along(pony).filter(x => x.p.z < -0.08 && BAND(x.az, x.el)), free = points(hair).filter(x => x.el > 50);
    check(under.length > 20 && under.every(x => x.d < 0.1105), 'a band: the loose hair goes under it', under.filter(x => x.d >= 0.1105).length);
    check(free.length === top.length && free.every((x, i) => x.p.distanceTo(top[i].p) < 1e-6), 'on top of the head the hair is untouched');
    check(T.length > 300 && T.every(x => x.d > 0.1155), 'the ponytail hangs over the band', [T.length, Math.min(...T.map(x => x.d))]);
    // as a whole: the strands keep their places to each other at every height, or they cross in a crease
    const P = points(pony), Q = points(strands('x', tail())), by = new Map();
    let apart = 0;
    P.forEach((x, i) => { const y = Math.round(Q[i].p.y * 100), a = x.p.z - Q[i].p.z, b = by.get(y); if (x.i % 4 === 0 && !x.e) return; if (!b) by.set(y, [a, a]); else { b[0] = Math.min(b[0], a); b[1] = Math.max(b[1], a); apart = Math.max(apart, b[1] - b[0]); } });
    check(apart < 0.006, 'as a whole: at one height every strand goes the same way out', apart);
  }

  // ---- 3b. a cloth over the lower face on another person's head (seen live 2026-12-23: a nose and lips through a bandana made for Jason's face)
  {
    const nosed = () => { const v = figure(), o = v.base.root.children.find(x => x.isMesh), at = o.geometry.getAttribute('position'), p = new THREE.Vector3(); let k = 0;
      for (let i = 0; i < at.count; i++) { const w = where(p.fromBufferAttribute(at, i)); if (Math.abs(Math.abs(w.az) - 180) < 9 && Math.abs(w.el + 22) < 9) { p.multiplyScalar(1.1); at.setXYZ(i, p.x, p.y, p.z); k++; } }
      return {v, o, k}; };
    const pts = o => { const at = o.geometry.getAttribute('position'), p = new THREE.Vector3(); return Array.from({length: at.count}, (_, i) => where(p.fromBufferAttribute(at, i))); };
    const FACE = (az, el) => Math.abs(Math.abs(az) - 180) < 70 && el < -6 && el > -70, a = nosed(), was = pts(a.o), cloth = wear(a.v, 'cloth', ball(0.104, FACE, true));
    hats(a.v, {hats: [cloth]});
    const now = pts(a.o), nose = now.filter((x, i) => was[i].d > 0.105);
    check(a.k > 10 && nose.length === a.k && nose.every(x => x.d < 0.104 && x.d > 0.1), 'a cloth over the lower face: a nose that comes through it goes in under it', [a.k, nose.length, Math.max(...nose.map(x => x.d))]);
    check(now.every((x, i) => was[i].d > 0.105 || Math.abs(x.d - was[i].d) < 1e-6), '... and nothing else of the head moves');
    hats(a.v, {hats: []});
    check(pts(a.o).every((x, i) => Math.abs(x.d - was[i].d) < 1e-6), '... taken off: the nose is back');
    const b = nosed(), was2 = pts(b.o), strap = wear(b.v, 'strap', ball(0.104, (az, el) => el < -20 && el > -25, true));
    hats(b.v, {hats: [strap]});
    check(pts(b.o).every((x, i) => Math.abs(x.d - was2[i].d) < 1e-6), 'a thin strap there (nothing over or under it) moves nothing');
  }

  // ---- 4. masks closed all around: no hair at all, and no beard under them; it all comes back
  {
    const FACE = (az, el) => !(Math.abs(az) > 145 && el > -12 && el < 22);
    for (const [what, keep] of [['a ski mask down to the neck', FACE], ['a whole animal head whose neck piece lies open on the shoulders', (az, el) => FACE(az, el) === true && (el > -50 || Math.abs(az) < 110) || Math.abs(az) > 145 && el > -30]]) {
      const v = figure(), hair = strands('hair_0', loose(700, 0.05)), pony = strands('hair_1', tail()), beard = strands('beard_0', Array.from({length: 60}, (_, i) => [dir(180 + i % 30 - 15, -35 - i % 7).multiplyScalar(R), dir(180 + i % 30 - 15, -38 - i % 7).multiplyScalar(R + 0.02)]));
      const root = wear(v, 'hair', hair, pony, beard), mask = wear(v, 'mask', ball(0.115, keep, true)), was = [hair, pony, beard].map(copy);
      hats(v, {hats: [mask], hair: [root], beards: new Set([beard])});
      check(hair.geometry.instanceCount === 0 && pony.geometry.instanceCount === 0, what + ': none of the hair is drawn', [hair.geometry.instanceCount, pony.geometry.instanceCount]);
      check(!points(beard).some(x => keep(x.az, x.el) && x.d > 0.111), what + ': no beard comes through it');
      hats(v, {hats: [], hair: [root], beards: new Set([beard])});
      check([hair, pony, beard].every((o, i) => same(copy(o), was[i]) && o.geometry.instanceCount === Infinity), what + ', taken off: all of it is back');
    }
    // a helmet is open at the neck: long hair comes out below it
    const HELM = (az, el) => el > -38 && !(Math.abs(az) > 140 && el < 25), v = figure();
    const long = strands('hair_0', Array.from({length: 200}, (_, i) => { const a = dir(i % 100 - 50, 10 - i % 20).multiplyScalar(R + 0.002); return [a, dir(i % 100 - 50, -40).multiplyScalar(R + 0.012), dir(i % 100 - 50, -40).multiplyScalar(R + 0.012).add(new THREE.Vector3(0, -0.12, 0))]; }));
    const root = wear(v, 'hair', long), helmet = wear(v, 'helmet', ball(0.125, HELM, true));
    hats(v, {hats: [helmet], hair: [root]});
    check(long.geometry.instanceCount === 400 && points(long).filter(x => x.p.y < -0.15).length === 200, 'a helmet, open at the neck: the long hair hangs out below it, none is gone', long.geometry.instanceCount);
  }

  // ---- 5. a bandana: only the beard goes under it. An ear under a mask goes under it and comes back
  {
    const BAND = (az, el) => el > -60 && el < -8, v = figure(), at = az => [dir(az, 5).multiplyScalar(R), dir(az, -20).multiplyScalar(R + 0.03), dir(az, -45).multiplyScalar(R + 0.03)];
    const hair = strands('hair_0', Array.from({length: 40}, (_, i) => at(i - 20))), beard = strands('beard_0', Array.from({length: 40}, (_, i) => at(160 + i))), root = wear(v, 'hair', hair, beard), cloth = wear(v, 'cloth', ball(0.112, BAND));
    const was = copy(hair);
    hats(v, {faces: [cloth], hair: [root], beards: new Set([beard])});
    check(same(copy(hair), was) && points(beard).filter(x => BAND(x.az, x.el)).every(x => x.d < 0.112), 'a bandana: the hair lies on it, the beard goes under it', points(beard).filter(x => BAND(x.az, x.el) && x.d >= 0.112).length);
    const w = figure(), ear = new THREE.Mesh(new THREE.SphereGeometry(0.012, 24, 16), new THREE.MeshBasicMaterial());
    ear.position.copy(dir(90, 0).multiplyScalar(R + 0.004)); w.base.root.add(ear);
    const pos = ear.geometry.getAttribute('position'), first = Float32Array.from(pos.array), mask = wear(w, 'mask', ball(0.112, (az, el) => el > -70, false));
    const far = () => { let d = 0; const p = new THREE.Vector3(); for (let i = 0; i < pos.count; i++) d = Math.max(d, p.fromBufferAttribute(pos, i).add(ear.position).length()); return d; }, free = far();
    hats(w, {hats: [mask]});
    const under = far();
    hats(w, {hats: []});
    check(free > 0.115 && under < 0.1115 && same(first, pos.array), 'an ear goes under a tight mask, and is as before without it', [free, under]);
  }

  // ---- 6. what lies inside the head presses no hair (the end of a mask's loop)
  {
    const v = figure(), hair = strands('hair_0', loose()), root = wear(v, 'hair', hair), was = copy(hair), loop = wear(v, 'loop', ball(0.097, (az, el) => el > 0 && el < 12));
    check(hats(v, {hats: [loop], hair: [root]}) === 0 && same(copy(hair), was), 'a loop that lies inside the head leaves the hair alone');
  }

  // ---- 7. comb: smooth strands over the skin
  {
    // strands of two straight pieces around the head: in the middle of each they are 2 cm inside it, as in the game's own files
    const v = figure(), arcs = Array.from({length: 90}, (_, i) => [dir(i * 4, 70).multiplyScalar(R + 0.001), dir(i * 4, 15).multiplyScalar(R + 0.001), dir(i * 4, -40).multiplyScalar(R + 0.001)]);
    const hair = strands('hair_0', arcs), root = wear(v, 'hair', hair), dip = o => { const a = points(o); let d = 1; for (let i = 0; i < a.length; i += 2) d = Math.min(d, a[i].d, a[i + 1].d, a[i].p.clone().add(a[i + 1].p).multiplyScalar(0.5).length()); return d; };
    const was = dip(hair), n = H.comb(THREE, v, root), A = points(hair);
    check(was < 0.09 && dip(hair) > R - 0.0006, 'comb: no strand goes through the head (the hair on top was drawn under the skin)', [was, dip(hair)]);
    let most = 0; for (let i = 0; i < A.length; i += 2) most = Math.max(most, A[i].p.distanceTo(A[i + 1].p));
    check(n === A.length / 2 && n > 90 * 20 && most < 0.012, 'comb: a curve of short pieces instead of two straight ones', [n, most]);
    check(H.comb(THREE, v, root) === 0, 'comb again with nothing changed: nothing to do');
    const now = copy(hair);
    v.base.pose = 'relaxed'; H.comb(THREE, v, root);
    check(same(copy(hair), now), 'a new pose: worked out again from the file\'s own points, not from the curves');
    const G = hair.geometry;
    check(G.getAttribute('s3dLoose').count === n && G.getAttribute('s3dAhead').count === n && [...G.getAttribute('s3dAhead').array].every(x => x === 0), 'each piece knows how loose it hangs; without a jacket nothing is drawn nearer');
    // brows, lashes: the long loose hairs among them go, the rest keep their points
    const b = figure(), short = Array.from({length: 30}, (_, i) => [dir(170 + i / 2, 8).multiplyScalar(R + 0.001), dir(171 + i / 2, 9).multiplyScalar(R + 0.004)]), stray = Array.from({length: 5}, (_, i) => [dir(170 + i, 8).multiplyScalar(R), dir(150 + i, -20).multiplyScalar(R + 0.02)]);
    const brow = strands('brows_1', [...short, ...stray]), kept = copy(strands('x', short));
    H.comb(THREE, b, wear(b, 'hair', brow));
    check(same(copy(brow), kept), 'brows: the long hairs among them are left out, the others stay as they are');
    // a few single hairs beside thousands are scratches on the skin; in a small file they are all there is
    const big = figure(), few = strands('hair_2', arcs.slice(0, 20)), many = strands('hair_0', loose(4200, 0.02)), alone = strands('hair_2', arcs.slice(0, 20)), some = strands('hair_0', loose(900, 0.02)), s = figure();
    H.comb(THREE, big, wear(big, 'hair', many, few)); H.comb(THREE, s, wear(s, 'hair', some, alone));
    check(few.visible === false && few.userData.s3dNone === true && many.visible && alone.visible && !alone.userData.s3dNone, 'twenty loose hairs beside thousands are not drawn; in a file of few strands they are');
    const fit = read('stage3d-fit.js'), stage = read('stage3d.js');
    check(/o\.visible = U\.sgHidden !== true && U\.s3dNone !== true && !own\.gone;/.test(fit) && /s3dNone/.test(stage.slice(stage.indexOf('hairParts()'))), 'and nothing that shows and hides pieces (cull(), hairParts()) brings them back');
    // thin files get each strand twice in high quality; the number of pieces has a limit for every quality
    const hd = figure('hd'), h1 = strands('hair_0', arcs); H.comb(THREE, hd, wear(hd, 'hair', h1));
    check(Math.abs(points(h1).length / 2 / n - 2) < 0.05, 'high quality: a file of few strands has each one twice', points(h1).length / 2 / n);
    const S = H.SET, lots = strands('hair_0', Array.from({length: 6000}, (_, i) => { const a = dir(i * 0.06, 20 - i % 40).multiplyScalar(R + 0.004); return [a, a.clone().add(new THREE.Vector3(0, -0.1, -0.01)), a.clone().add(new THREE.Vector3(0, -0.2, -0.01))]; }));
    for (const q of ['simple', 'web']) { const w = figure(q), o = strands('x', []); o.geometry = lots.geometry.clone(); o.name = 'hair_0'; const c = H.comb(THREE, w, wear(w, 'hair', o)); check(c > S.most[q] * 0.5 && c < S.most[q] * 1.25, `quality ${q}: about ${S.most[q]} pieces at most`, c); }
    // the colours of the parts come closer to each other, no two strands are quite the same
    const t = figure(), light = strands('hair_0', arcs.slice(0, 45), 0.3), dark = strands('hair_1', arcs.slice(45), 0.1), mean = o => { const c = o.geometry.getAttribute('instanceColorStart').data.array; return c.reduce((a, x) => a + x, 0) / c.length; };
    H.comb(THREE, t, wear(t, 'hair', light, dark));
    check(mean(light) / mean(dark) < 2 && mean(light) > mean(dark), 'two parts of one hairstyle: three times as bright in the file, less than twice as bright here', mean(light) / mean(dark));
    check(new Set([...light.geometry.getAttribute('instanceColorStart').data.array].map(x => x.toFixed(4))).size > 40, 'no two strands are quite the same brown');
  }

  // ---- 8. hair on a jacket: the jacket is drawn nearer than it is, so the hair on it is too; under the brim of a hat not (it would show through)
  {
    const tube = (r, y0, y1) => { const g = new THREE.CylinderGeometry(r, r, y1 - y0, 96, 24, true); g.translate(0, (y0 + y1) / 2, 0); const root = new THREE.Group(); root.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial())); return root; };
    const v = figure(), long = Array.from({length: 120}, (_, i) => { const az = i % 60 - 30, out = dir(az, 0); return [dir(az, 35).multiplyScalar(R + 0.002), dir(az, 5).multiplyScalar(R + 0.002), out.clone().multiplyScalar(0.118).setY(-0.05), out.clone().multiplyScalar(0.122).setY(-0.12), out.clone().multiplyScalar(0.124).setY(-0.2)]; });
    const hair = strands('hair_0', long), root = wear(v, 'hair', hair), jacket = wear(v, 'jacket', tube(0.115, -0.26, -0.045));
    H.comb(THREE, v, root, true, [jacket], [], new Set([jacket]));
    const A = points(hair, 's3dAhead'), on = A.filter(x => x.p.y < -0.08), up = A.filter(x => x.p.y > 0.005);
    check(on.length > 200 && on.every(x => x.more === 1) && up.length > 50 && up.every(x => x.more === 0), 'hair on a jacket is drawn as much nearer as the jacket, the hair on the head is not', [on.filter(x => x.more !== 1).length, up.filter(x => x.more).length]);
    check(A.every(x => Math.hypot(x.p.x, x.p.z) > 0.1145 || x.p.y > -0.05), 'and it lies on the jacket, not in it');
    H.comb(THREE, v, root, true, [jacket], [], new Set());
    // the same with a hat that has a brim all around: 17 cm out, 3 cm below the middle of the head
    const w = figure(), h2 = strands('hair_0', long), r2 = wear(w, 'hair', h2), j2 = wear(w, 'jacket', tube(0.115, -0.26, -0.045)), hat = ball(0.115, (az, el) => el > 5, true), brim = new THREE.Mesh(new THREE.CylinderGeometry(0.112, 0.17, 0.04, 96, 12, true), new THREE.MeshBasicMaterial());
    brim.position.y = -0.01; hat.add(brim);
    const worn = wear(w, 'hat', hat);
    H.comb(THREE, w, r2, true, [j2], [], new Set([j2]));
    hats(w, {hats: [worn], hair: [r2]});
    const cross = along(h2).filter(x => { const r = Math.hypot(x.p.x, x.p.z); return r > 0.117 && r < 0.17 && x.p.y > 0.01 - (r - 0.112) / 0.058 * 0.04 + 0.002; });
    check(!cross.length, 'and none of it goes up through the brim', [cross.length, cross[0]]);
    const B = points(h2, 's3dAhead'), near = B.filter(x => x.p.y > -0.034 && x.p.y < -0.01), below = B.filter(x => x.p.y < -0.085);
    check(near.length > 20 && near.every(x => x.more < 0.2) && below.length > 100 && below.every(x => x.more === 1), 'under a brim the hair is not drawn nearer, or it would show through it; farther down it is', [near.filter(x => x.more >= 0.2).length, below.filter(x => x.more !== 1).length]);
    hats(w, {hats: [], hair: [r2]});
    check(points(h2, 's3dAhead').filter(x => x.p.y < -0.08).every(x => x.more === 1), 'the hat taken off: as before');
    // a bandana at the neck: the hair lies on it, a beard does not (it goes under it)
    const n = figure(), h3 = strands('hair_0', long), beard = strands('beard_0', long.map(s => s.map(p => p.clone().setZ(-p.z)))), scarf = wear(n, 'scarf', tube(0.13, -0.2, -0.045));
    H.comb(THREE, n, wear(n, 'hair', h3, beard), true, [], [scarf]);
    const far = (o, test) => points(o).filter(x => x.p.y < -0.07 && x.p.y > -0.19).every(x => test(Math.hypot(x.p.x, x.p.z)));
    check(far(h3, r => r > 0.1295) && far(beard, r => r < 0.1295), 'the hair lies on a bandana, the beard stays under it');
  }

  // ---- 8b. small things: a suit's tight hood, a strap far below the hat, short hair at a collar
  {
    const HOOD = (az, el) => el > -65 && !(Math.abs(az) > 135 && el > -40 && el < 30), chin = Array.from({length: 60}, (_, i) => [dir(150 + i, -46).multiplyScalar(R), dir(150 + i, -50).multiplyScalar(R + 0.012)]);
    for (const [what, r, gone] of [['tight hood (4 mm over the skin)', 0.104, true], ['loose hood (1 cm)', 0.11, false]]) {
      const v = figure(), hair = strands('hair_0', loose()), beard = strands('beard_1', chin), root = wear(v, 'hair', hair, beard), hood = wear(v, 'suit', ball(r, HOOD));
      hats(v, {hoods: [hood], hair: [root], beards: new Set([beard])});
      const out = along(hair).filter(x => HOOD(x.az, x.el) && HOOD(x.az * 1.05, x.el) && x.d > r + 0.0005).length, chins = beard.geometry.instanceCount === 0 || !along(beard).some(x => HOOD(x.az, x.el) && x.d > r + 0.0005);
      check(gone ? !out && chins : hair.geometry.instanceCount > 0, `a ${what}: ${gone ? 'no hair and no beard comes through it' : 'the hair is not taken away'}`, [out, chins, hair.geometry.instanceCount]);
    }
    // a ranger's hat has a thin strap at the nape, far below its rim: the hair there is as with the same hat without it
    const hatOf = strap => (az, el) => el > 14 || strap && Math.abs(az) < 75 && el > -52 && el < -44, one = strap => { const v = figure(), hair = strands('hair_0', loose(1400)), root = wear(v, 'hair', hair); hats(v, {hats: [wear(v, 'hat', ball(0.113, hatOf(strap), true))], hair: [root]}); return copy(hair); };
    const bare = one(false), with_ = one(true), was = copy(strands('x', loose(1400)));
    check(same(bare, with_) && !same(bare, was), 'a strap far below the hat presses no hair and hides none');
    // short hair at the nape goes under a collar, long hair lies on it; a part with nothing left is not drawn, and comes back without the jacket
    const tube = (r, y0, y1) => { const g = new THREE.CylinderGeometry(r, r, y1 - y0, 96, 24, true); g.translate(0, (y0 + y1) / 2, 0); const root = new THREE.Group(); root.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial())); return root; };
    const at = (az, long) => { const a = dir(az, -12).multiplyScalar(R + 0.001); return [a, a.clone().add(new THREE.Vector3(0, -long / 2, 0)).multiplyScalar(1.02), a.clone().add(new THREE.Vector3(0, -long, 0)).multiplyScalar(1.04)]; };
    const v = figure(), short = strands('hair_0', Array.from({length: 100}, (_, i) => at(i % 50 - 25, 0.045)));
    const root = wear(v, 'hair', short), jacket = wear(v, 'jacket', tube(0.106, -0.26, -0.04)), r = x => Math.hypot(x.p.x, x.p.z);
    H.comb(THREE, v, root, true, [jacket], [], new Set([jacket]));
    const S = along(short).filter(x => x.p.y < -0.05);
    check(S.every(x => r(x) < 0.106) && along(short).some(x => x.p.y > -0.04), 'short hair at the nape goes in under a collar', [S.length, S.filter(x => r(x) >= 0.106).length]);
    const w = figure(), low = strands('hair_1', Array.from({length: 100}, (_, i) => [dir(i % 50 - 25, -32).multiplyScalar(R + 0.001), dir(i % 50 - 25, -35).multiplyScalar(R + 0.002), dir(i % 50 - 25, -38).multiplyScalar(R + 0.003)]));
    const r2 = wear(w, 'hair', strands('hair_0', loose(300)), low), tight = wear(w, 'jacket', tube(0.09, -0.26, -0.045)), none = () => low.visible === false && low.userData.s3dNone === true;
    H.comb(THREE, w, r2, true, [tight], [], new Set([tight]));
    check(none(), 'a part that is under the collar as a whole is not drawn', points(low).slice(0, 2));
    H.comb(THREE, w, r2, true, [tight], [], new Set([tight]));
    check(none(), 'nor when nothing has changed');
    H.comb(THREE, w, r2, true, [], [], new Set());
    check(low.userData.s3dNone !== true && points(low).length > 100, 'without the jacket it is back');
  }

  // ---- 9. the light on the hair: the changes find their places in the real shader of the fat lines; the sway comes to rest
  {
    const v = figure(), hair = strands('hair_0', loose(200)), root = wear(v, 'hair', hair), m = hair.material;
    H.comb(THREE, v, root); H.light(THREE, v, root);
    const sh = {uniforms: {}, vertexShader: m.vertexShader, fragmentShader: m.fragmentShader};
    let error = '';
    try { m.onBeforeCompile(sh); } catch (e) { error = e.message; }
    check(!error && ['s3dSwing( instanceStart, s3dLoose.x )', 's3dSwing( instanceEnd, s3dLoose.y )', 'clip.z -= s3dFront', 'linewidth * 0.5 * vS3dWide'].every(x => sh.vertexShader.includes(x)) && sh.fragmentShader.includes('diffuseColor.rgb = s3dLit( diffuseColor.rgb );')
      && ['s3dMid', 's3dKey', 's3dTwist', 's3dFront', 's3dPx'].every(k => sh.uniforms[k]), 'light: every change finds its place in the shader of ui/vendor/three', error);
    const s = {}; let far = 0, n = 0;
    for (let i = 0; i < 8; i++) { H.turned(s, 0.12, 1000 + i * 16); far = Math.max(far, Math.abs(s.s3dSway.x)); }
    while (H.turned(s, 0, 1128 + n * 16) && n < 400) n++;
    check(far > 0.2 && far <= 0.6 && n > 20 && n < 200 && s.s3dSway.x === 0, 'turned: the hair stays behind, swings back and comes to rest', [far, n]);
  }

  // ---- 9. 2026-12-23 the small face pictures (Mandy's card had black hair, she is blonde in the game): face() on made-up pictures of the same
  // size and place as Save Garage's: a head turned to the left, eyes, mouth, the women's white shirt
  {
    const W = 256, put = (o, x, y, c) => { const i = (y * W + x) * 4; o[i] = c[0]; o[i + 1] = c[1]; o[i + 2] = c[2]; o[i + 3] = 255; }, get = (o, x, y) => [...o.slice((y * W + x) * 4, (y * W + x) * 4 + 4)];
    const pic = ({skin = [203, 160, 136], hair = null, man = false, beard = null, chin = null}) => {
      const o = new Uint8ClampedArray(W * W * 4);
      for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
        const e = ((x - 122) / 54) ** 2 + ((y - 142) / 84) ** 2, n = (x * 7 + y * 13) % 5;
        if (y >= 206 && Math.abs(x - 130) < 24 + (y - 206) * 2.4) put(o, x, y, !man && y >= 224 ? [238, 237, 235] : skin);
        if (e <= 1) put(o, x, y, skin);
        if (beard && e <= 1.04 && y > 176 && x < 160 && !(y < 200 && x > 90 && x < 126)) put(o, x, y, beard.map(v => v + n));
        if (hair && ((x - 128) / 64) ** 2 + ((y - 128) / 88) ** 2 <= 1 && (y < 96 || x > 172 && y < 170)) put(o, x, y, hair.map(v => v + n));
        if (chin && e <= 1 && y > 206) put(o, x, y, chin);
      }
      for (const x0 of [82, 118]) for (let y = 132; y < 138; y++) for (let x = x0; x < x0 + 14; x++) put(o, x, y, Math.abs(x - x0 - 7) < 3 ? [20, 16, 14] : [214, 212, 210]);
      for (let x = 88; x < 122; x++) for (let y = 189; y < 191; y++) if (!beard) put(o, x, y, [70, 26, 24]);
      return o;
    };
    const blonde = ['#e6d8b8', '#d6bd8a'], black = ['#191310', null], light = c => 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2];
    const run = (p, t, man) => { const o = pic({...p, man}), a = o.slice(), n = H.face(o, W, W, t, man); return {o, a, n, same: (x, y) => get(o, x, y).join() === get(a, x, y).join()}; };
    const still = r => r.same(89, 135) && r.same(83, 135) && r.same(100, 190) && r.same(100, 160) && r.same(5, 5);
    let r = run({hair: [6, 5, 4]}, {hair: blonde, beard: null}, false);
    check(r.n > 3000 && light(get(r.o, 130, 60)) > 150 && get(r.o, 130, 60)[0] > get(r.o, 130, 60)[2] + 20 && light(get(r.o, 182, 150)) > 120 && still(r) && r.same(60, 245), 'small picture: nearly black hair takes the blonde of the game; eyes, mouth, skin, shirt and the empty corner stay', [r.n, get(r.o, 130, 60)]);
    r = run({hair: [236, 234, 231]}, {hair: black, beard: null}, false);
    check(r.n > 3000 && light(get(r.o, 130, 60)) < 45 && still(r) && r.same(60, 245), 'small picture: white hair (the people without a name) takes their black; the white shirt and the white of the eyes stay', [r.n, get(r.o, 130, 60), get(r.o, 60, 245)]);
    r = run({hair: [24, 19, 16]}, {hair: black, beard: null}, false);
    check(r.n === 0 && r.o.join() === r.a.join(), 'small picture: that colour already: not touched');
    r = run({}, {hair: blonde, beard: null}, true);
    check(r.n === 0, 'small picture: a bald head stays bald', r.n);
    r = run({hair: [6, 5, 4]}, null, false); const r2 = run({hair: [6, 5, 4]}, {hair: null, beard: blonde}, false);
    check(r.n === 0 && r2.n === 0 && H.face(new Uint8ClampedArray(12), 256, 256, {hair: blonde}, false) === 0 && H.face(new Uint8ClampedArray(W * W * 4), W, W, {hair: ['red', null]}, false) === 0, 'small picture: no known colour, a woman with only a beard colour, an odd size, an empty picture: not touched');
    r = run({hair: [236, 234, 231], beard: [236, 234, 231]}, {hair: black, beard: ['#7a3b1c', null]}, true);
    check(light(get(r.o, 130, 60)) < 45 && get(r.o, 104, 214)[0] > get(r.o, 104, 214)[2] + 40 && light(get(r.o, 104, 214)) < 130 && r.same(89, 135) && r.same(83, 135), 'small picture: a white beard takes the beard colour, the hair its own', [get(r.o, 130, 60), get(r.o, 104, 214)]);
    r = run({hair: [236, 234, 231], beard: [236, 234, 231]}, {hair: black, beard: null}, true);
    check(light(get(r.o, 104, 214)) < 45, 'small picture: a white beard without a known colour takes the hair\u2019s, as on the figure', get(r.o, 104, 214));
    r = run({hair: [6, 5, 4], beard: [30, 22, 18]}, {hair: blonde, beard: null}, true);
    check(light(get(r.o, 130, 60)) > 150 && r.same(104, 214), 'small picture: a dark beard without a known colour stays dark', get(r.o, 104, 214));
    r = run({skin: [84, 56, 44], hair: [3, 2, 2], chin: [27, 17, 13]}, {hair: ['#e8e3d8', null], beard: null}, true);
    check(light(get(r.o, 130, 60)) > 150 && r.same(110, 214) && r.same(100, 160), 'small picture: dark skin and its own shade under the chin stay', [get(r.o, 110, 214)]);
  }

  // ---- 2026-12-25 braids over a crop top (the owner's own look): 35 cm long, in the file up to 6 cm inside the chest. They lie on the top to their end,
  // hang down from it, and lie anew when the body sliders have made the chest bigger
  {
    const v = figure(), top = ball(0.17), chest = ball(0.165), at = new THREE.Vector3(0, -0.36, -0.02);
    top.position.copy(at); chest.position.copy(at); v.base.root.add(chest); v.base.root.add(top); v.slots.set('top', {root: top});
    const braid = Array.from({length: 14}, (_, i) => { const x = 0.05 + i * 0.0006, s = [[0.095, -0.02, 0.01], [0.09, -0.1, 0.03], [x, -0.17, 0.05], [x, -0.24, 0.08], [x, -0.31, 0.09], [x, -0.38, 0.09], [x, -0.45, 0.10]]; return s.map(p => new THREE.Vector3(...p)); });
    const hair = strands('hair_0', braid), root = wear(v, 'hair', hair), out = r => Math.min(...along(hair).filter(q => q.p.distanceTo(at) < 0.4).map(q => q.p.distanceTo(at) - r));
    const was = out(0.17), n = H.comb(THREE, v, root, true, [top], [], new Set()), now = out(0.17), low = Math.min(...points(hair).map(q => q.p.y));
    check(was < -0.045 && n > 0 && now > 0 && low < -0.4, 'long braids: deep inside the chest in the file, they lie on the top down to their end', {was, now, low});
    check(H.comb(THREE, v, root, true, [top], [], new Set()) === 0, 'long braids: nothing new, nothing to do');
    v.base.root.userData.s3dShape = 1;
    check(H.comb(THREE, v, root, true, [top], [], new Set()) === 0, 'the body sliders moved something the hair does not lie on: the hair stays');
    for (const o of [top.children[0], chest.children[0]]) { const p = o.geometry.getAttribute('position'); for (let i = 0; i < p.array.length; i++) p.array[i] *= 1.12; p.needsUpdate = true; }
    v.base.root.userData.s3dShape = 2; const again = H.comb(THREE, v, root, true, [top], [], new Set()), big = out(0.17 * 1.12);
    check(again > 0 && big > -0.0005, 'a bigger chest (the body sliders): the braids lie on it again', {again, big});
  }

  console.log(`${ok} of ${ok + bad} passed`);
  process.exitCode = bad ? 1 : 0;
})().catch(e => { console.error(e); process.exitCode = 1; });
