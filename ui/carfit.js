'use strict';
// Car Editor: the real fit check (Trial, 2026-12-16; the owner: "I want it perfect ... they fit the car exactly, stick to the car").
// Does a part of another car sit right on this car? Pure functions, no page and no three.js: the 3D stage (ui/car3d.js) hands in
// the triangles it draws, tools/car_fit_data.mjs hands in the same from the files, and the node tests run them too.
// The save holds only the part's word, never a place or a size: the game puts the part's model on this car's joint of the same
// name (Save Garage's garagepartswap reading of the game data). So nothing here moves or scales a part: it only measures where
// the part lands and says so. Point to triangle distance after C. Ericson, Real-Time Collision Detection (2005), 5.1.5; the
// first live probe of it was the lead's probe_fit.js. Based on Save Garage by NotHGM; see NOTICE.md.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
(function (root, make) {
  const api = make();
  if (typeof module === 'object' && module.exports) module.exports = api; else root.CarFit = api;
})(typeof self !== 'undefined' ? self : this, function () {
  // ---- what kind of place: an add-on sits on the car, a panel stands in for one of the car's own panels
  const ADDON = /^(spoiler|roof_spoiler|boot_lip_spoiler|roof_attachments|roof_accessories|roof_extras|roof_scoops|intakes|induction|snorkel|lights_roof|lights_truckbed|searchlight|sirens_\w+|exhaust|wing_mirrors|aerials|aerial_mounts|towing|towing_front|bullbars|sidesteps|sidestep_[lr]|truckbed|truckbed_accessories|truckbed_extras|skidplate|curbfeelers|wheelie_bar|spare_wheels|mudflaps_[fr]|bumper_f_canards|bumper_[fr]_accessories|bonnet_accessories|bonnet_catches|boot_accessories|fuel_tank|drag_chute|utility|badges|sign_mesh|flag)$/;
  const INSIDE = /^(steering|seat_lf|seat_rf|seats|interior|interior_\w+|doorcard|plaques)$/;      // (2.1.8: plaques are on the dashboard)
  const PANEL = /^(bumper_f|bumper_r|bonnet|boot|wing_l|wing_r|wings|doors|doors_front|doors_rear|grill|skirts|skirt_splitter|splitter|diffuser|roof|body_kit|arch_covers|main_trim|headlights|lights_front|windows)$/;
  const WHEEL = /^(rims(_front|_rear)?|tyres(_rear)?|brakediscs(_rear)?|calipers(_front|_rear)?|lights_rims(_rear)?)$/;
  const DECAL = /^(livery|46268fee|sticker|stickers_\w+|badges_sticker|mudflaps_stickers)$/;
  // the side a panel meets the car on: [axis 0 x, 1 y, 2 z; face 0 min, 1 max] in the 3D files' axes (x right, y up, z to the back)
  // the joints a factory panel of the body hangs on, when the manifest does not say which triangles a new one hides
  // 2.1.8: the car's own mirrors too, when they are part of the body (another car's mirrors stood inside them)
  const PANEL_BONES = {bumper_f: ['bumper_f'], bumper_r: ['bumper_r'], bonnet: ['bonnet'], boot: ['boot'], wing_l: ['wing_lf'], wing_r: ['wing_rf'], grill: ['grill'], roof: ['roof'], wing_mirrors: ['mirror_l', 'mirror_r']};
  const ATTACH = {bumper_f: [2, 1], bumper_r: [2, 0], grill: [2, 1], splitter: [1, 1], skirt_splitter: [1, 1], diffuser: [1, 1], bonnet: [1, 0], boot: [1, 0], roof: [1, 0],
    wing_l: [0, 1], wing_r: [0, 0], skirts: [1, 1], doors: [0, 1], doors_front: [0, 1], doors_rear: [0, 1], headlights: [2, 1], lights_front: [2, 1]};
  const NONE = /^(chassis|chassis_damage|plate_\w+|bodyshell|heli_body|paint\d.*|manufacturer_paint\w*|tracker|wear\w*|dirt|engine_wear)$/;
  function kindOf(place, drawn = true) {
    if (NONE.test(place)) return 'none';
    if (WHEEL.test(place)) return 'wheel';
    if (DECAL.test(place)) return 'decal';
    if (place === 'cargo') return 'cargo';
    if (!drawn) return 'setting';
    if (PANEL.test(place)) return 'panel';
    if (INSIDE.test(place)) return 'inside';
    return ADDON.test(place) ? 'addon' : 'addon';
  }

  // ---- the limits. Each one is taken from the cars' OWN parts on their OWN cars (tools/car_fit_data.mjs: at least 97 of 100
  // of them pass, per place); engine/neon/car_geometry.json brings the measured ones, these are the starting values until it
  // has come. All in cm, shares 0..1.
  const BASE = {
    addon: {gap: 2, side: 5, below: 1, inside: 0.6},
    inside: {gap: 3, side: 8, below: 1},
    panel: {gap: 2, side: 5, below: 1, attach: 5, height: 5, middle: 5},
  };
  let RULES = {kinds: BASE, places: {}}, LACKS = null;
  // 2.1.25 the guns of armed vehicles (engine car_guns.py): on another vehicle the game puts one in the middle (no vehicle has their
  // joints), so it is never fitted to the car in the 3D view: only how much of it the body hides is measured and said
  let GUNS = new Set();
  const setRules = r => { if (r && r.kinds) RULES = {kinds: Object.assign({}, BASE, r.kinds), places: r.places || {}}; return RULES; };
  // 2026-12-16 live check: the share inside the car is taken per place only (own hood scoops and roll cages are inside by nature:
  // over all add-ons 97 of 100 allowed 100 %, and roof bars buried in a roof passed); a place without its own number keeps BASE's
  const limits = (place, kind) => {
    const p = RULES.places[place] || {}, L = Object.assign({}, BASE[kind] || BASE.addon, RULES.kinds[kind] || {}, p);
    if (p.inside === undefined && (BASE[kind] || {}).inside !== undefined) L.inside = BASE[kind].inside;
    // "hidden" means buried: at least a quarter of it inside the car (the sharp 3D files put up to 6 % of a wing that sits right
    // inside the lid's outline, the small ones 1 %)
    if (L.inside !== undefined) L.inside = Math.max(L.inside, 0.25);
    return L;
  };

  // ---- small geometry
  const box0 = () => [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
  function boxOf(p, b = box0()) {
    for (let i = 0; i < p.length; i += 3) for (let k = 0; k < 3; k++) { const v = p[i + k]; if (v < b[k]) b[k] = v; if (v > b[k + 3]) b[k + 3] = v; }
    return b;
  }
  const empty = b => !b || !(b[0] <= b[3]);
  const cm = v => Math.round(v * 1000) / 10;
  const r1 = v => (Math.abs(v) < 10 ? Math.round(v * 10) / 10 : Math.round(v));
  // squared distance from a point to a triangle (Ericson 5.1.5, closest point by Voronoi regions)
  function d2tri(px, py, pz, T, o) {
    const ax = T[o], ay = T[o + 1], az = T[o + 2];
    const abx = T[o + 3] - ax, aby = T[o + 4] - ay, abz = T[o + 5] - az, acx = T[o + 6] - ax, acy = T[o + 7] - ay, acz = T[o + 8] - az;
    const apx = px - ax, apy = py - ay, apz = pz - az;
    const d1 = abx * apx + aby * apy + abz * apz, d2 = acx * apx + acy * apy + acz * apz;
    let qx, qy, qz;
    if (d1 <= 0 && d2 <= 0) { qx = ax; qy = ay; qz = az; } else {
      const bpx = px - T[o + 3], bpy = py - T[o + 4], bpz = pz - T[o + 5], d3 = abx * bpx + aby * bpy + abz * bpz, d4 = acx * bpx + acy * bpy + acz * bpz;
      if (d3 >= 0 && d4 <= d3) { qx = T[o + 3]; qy = T[o + 4]; qz = T[o + 5]; } else {
        const vc = d1 * d4 - d3 * d2;
        if (vc <= 0 && d1 >= 0 && d3 <= 0) { const v = d1 / (d1 - d3); qx = ax + v * abx; qy = ay + v * aby; qz = az + v * abz; } else {
          const cpx = px - T[o + 6], cpy = py - T[o + 7], cpz = pz - T[o + 8], d5 = abx * cpx + aby * cpy + abz * cpz, d6 = acx * cpx + acy * cpy + acz * cpz;
          if (d6 >= 0 && d5 <= d6) { qx = T[o + 6]; qy = T[o + 7]; qz = T[o + 8]; } else {
            const vb = d5 * d2 - d1 * d6;
            if (vb <= 0 && d2 >= 0 && d6 <= 0) { const w = d2 / (d2 - d6); qx = ax + w * acx; qy = ay + w * acy; qz = az + w * acz; } else {
              const va = d3 * d6 - d5 * d4;
              if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { const w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); qx = T[o + 3] + w * (T[o + 6] - T[o + 3]); qy = T[o + 4] + w * (T[o + 7] - T[o + 4]); qz = T[o + 5] + w * (T[o + 8] - T[o + 5]); } else {
                const den = 1 / (va + vb + vc), v = vb * den, w = vc * den;
                qx = ax + abx * v + acx * w; qy = ay + aby * v + acy * w; qz = az + abz * v + acz * w;
              }
            }
          }
        }
      }
    }
    const dx = px - qx, dy = py - qy, dz = pz - qz;
    return dx * dx + dy * dy + dz * dz;
  }

  // the car without the part: its triangles (Float32Array, 9 numbers a triangle, metres) -> what the checks need, made once
  // per car and kept (a grid of the triangles, the car's outline seen from the three sides)
  const CELL = 0.08, HULL = 0.04, COARSE = 0.32;
  // region: only what is near this box is made (the part's box and a margin): a car of 100,000 triangles in a few ms
  const NEAR = 0.4;
  function prepBody(tris, region) {
    const n = tris.length / 9 | 0, box = boxOf(tris), grid = new Map(), coarse = new Map(), key = (x, y, z) => (x * 73856093) ^ (y * 19349663) ^ (z * 83492791);
    const R = region ? [region[0] - NEAR, region[1] - NEAR, region[2] - NEAR, region[3] + NEAR, region[4] + NEAR, region[5] + NEAR] : null;
    const use = new Uint8Array(n);
    for (let t = 0; t < n; t++) {
      const o = t * 9;
      let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
      for (let k = 0; k < 9; k += 3) { const x = tris[o + k], y = tris[o + k + 1], z = tris[o + k + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
      // which of the three outlines this triangle is seen in (bit 1 x, 2 y, 4 z), and the grid (8)
      let u = 15;
      if (R) {
        const inX = x1 >= R[0] && x0 <= R[3], inY = y1 >= R[1] && y0 <= R[4], inZ = z1 >= R[2] && z0 <= R[5];
        u = (inY && inZ ? 1 : 0) | (inX && inZ ? 2 : 0) | (inX && inY ? 4 : 0) | (inX && inY && inZ ? 8 : 0);
      }
      use[t] = u;
      { const q = key(Math.floor((x0 + x1) / 2 / COARSE), Math.floor((y0 + y1) / 2 / COARSE), Math.floor((z0 + z1) / 2 / COARSE)); let l = coarse.get(q); if (!l) coarse.set(q, l = []); l.push(o); }
      if (!(u & 8)) continue;
      for (let x = Math.floor(x0 / CELL); x <= Math.floor(x1 / CELL); x++) for (let y = Math.floor(y0 / CELL); y <= Math.floor(y1 / CELL); y++) for (let z = Math.floor(z0 / CELL); z <= Math.floor(z1 / CELL); z++) {
        const q = key(x, y, z); let l = grid.get(q); if (!l) grid.set(q, l = []); l.push(o);
      }
    }
    // the outline from each side: per cell of the other two axes the lowest and highest point of the car (sampled along each
    // triangle at HULL spacing). A point is inside the car when it lies between them seen from all three sides
    const hull = [0, 1, 2].map(() => new Map());
    let axes = 7;
    const mark = (x, y, z) => {
      const c = [Math.floor(x / HULL), Math.floor(y / HULL), Math.floor(z / HULL)], v = [x, y, z];
      for (let ax = 0; ax < 3; ax++) {
        if (!(axes & (1 << ax))) continue;
        const a = (ax + 1) % 3, b = (ax + 2) % 3, q = c[a] * 65536 + c[b], m = hull[ax].get(q);
        if (!m) hull[ax].set(q, [v[ax], v[ax]]); else { if (v[ax] < m[0]) m[0] = v[ax]; if (v[ax] > m[1]) m[1] = v[ax]; }
      }
    };
    const markAx = [0, 0, 0];
    for (let t = 0; t < n; t++) {
      if (!(use[t] & 7)) continue;
      const o = t * 9, A = [tris[o], tris[o + 1], tris[o + 2]], B = [tris[o + 3], tris[o + 4], tris[o + 5]], C = [tris[o + 6], tris[o + 7], tris[o + 8]];
      const len = Math.max(Math.hypot(B[0] - A[0], B[1] - A[1], B[2] - A[2]), Math.hypot(C[0] - A[0], C[1] - A[1], C[2] - A[2]), Math.hypot(C[0] - B[0], C[1] - B[1], C[2] - B[2]));
      const s = Math.min(40, Math.max(1, Math.ceil(len / HULL)));
      axes = use[t] & 7;
      for (let i = 0; i <= s; i++) for (let j = 0; i + j <= s; j++) { const u = i / s, w = j / s, r = 1 - u - w; mark(r * A[0] + u * B[0] + w * C[0], r * A[1] + u * B[1] + w * C[1], r * A[2] + u * B[2] + w * C[2]); }
    }
    return {tris, n, box, grid, coarse, key, hull, region: R};
  }
  // distance (m) from a point to the car's nearest triangle, at most `most`
  // exact up to 2 grid cells (16 cm); further away the nearest triangle among the coarse cells around (to about 1 m)
  function nearest(B, x, y, z, far = true) {
    const X = Math.floor(x / CELL), Y = Math.floor(y / CELL), Z = Math.floor(z / CELL);
    let best = Infinity;
    for (let r = 0; r <= 2; r++) {
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) for (let k = -r; k <= r; k++) {
        if (Math.max(Math.abs(i), Math.abs(j), Math.abs(k)) !== r) continue;
        const l = B.grid.get(B.key(X + i, Y + j, Z + k));
        if (l) for (const o of l) { const d = d2tri(x, y, z, B.tris, o); if (d < best) best = d; }
      }
      if (best <= (r * CELL) * (r * CELL)) return Math.sqrt(best);
    }
    if (best <= (2 * CELL) * (2 * CELL) || !far) return Math.sqrt(best);
    const cx = Math.floor(x / COARSE), cy = Math.floor(y / COARSE), cz = Math.floor(z / COARSE);
    for (let r = 0; r <= 3; r++) {
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) for (let k = -r; k <= r; k++) {
        if (Math.max(Math.abs(i), Math.abs(j), Math.abs(k)) !== r) continue;
        const l = B.coarse.get(B.key(cx + i, cy + j, cz + k));
        if (l) for (const o of l) { const d = d2tri(x, y, z, B.tris, o); if (d < best) best = d; }
      }
      if (best < Infinity && r >= 1) break;
    }
    return Math.min(Math.sqrt(best), 2);
  }
  // inside the car's outline from all three sides, by more than `by` metres
  function inside(B, x, y, z, by = 0.01) {
    const v = [x, y, z], c = [Math.floor(x / HULL), Math.floor(y / HULL), Math.floor(z / HULL)];
    for (let ax = 0; ax < 3; ax++) {
      const a = (ax + 1) % 3, b = (ax + 2) % 3, m = B.hull[ax].get(c[a] * 65536 + c[b]);
      if (!m || v[ax] < m[0] + by || v[ax] > m[1] - by) return false;
    }
    return true;
  }
  // at most `most` points of a list, spread over it
  function thin(p, most = 500) {
    const n = p.length / 3 | 0;
    if (n <= most) return p;
    const out = new Float32Array(most * 3), step = n / most;
    for (let i = 0; i < most; i++) { const o = Math.floor(i * step) * 3; out[i * 3] = p[o]; out[i * 3 + 1] = p[o + 1]; out[i * 3 + 2] = p[o + 2]; }
    return out;
  }

  // ---- measure: where the part landed, in numbers
  // part: {pts: Float32Array of its points (x, y, z, metres, as the stage draws it), place, home: its box on its own car or null,
  //        lost: true when a joint it hangs on is on no part of this car (then it is not drawn)}
  // body: prepBody() of everything else of the car that is shown (no wheels, no stickers, not the panel the part replaces)
  // own:  {box} of this car's own part of the place (for a panel: the factory panel, also when it is part of the body), or null
  // tyres: {ground: the lowest point of the car's own tyres (y, metres)}
  function measure(part, body, own, tyres) {
    const t0 = Date.now(), place = part.place || '', kind = kindOf(place);
    const m = {place, kind, v: 1};
    // a joint the part hangs on is on no file of this car: lost 'no' (the car's known joints, Save Garage's SKELETON, lack it: no
    // mount), else not known (its files are not here): not checked
    if (part.lost) return Object.assign(m, part.lost === 'unknown' ? {mountUnknown: true, ms: 0} : {lost: true, ms: 0});
    const pts = thin(part.pts || new Float32Array(0), 300), n = pts.length / 3 | 0;
    if (!n) return Object.assign(m, {nothing: true, ms: 0});
    const b = boxOf(pts);
    m.box = b.map(cm);
    if (tyres && Number.isFinite(tyres.ground)) m.below = cm(tyres.ground - b[1]);
    if (body && !body.grid && body.tris) body = prepBody(body.tris, b);
    if (body && body.n) {
      const ds = new Float32Array(n);
      let inn = 0;
      let close = false;
      for (let i = 0; i < n; i++) {
        const x = pts[i * 3], y = pts[i * 3 + 1], z = pts[i * 3 + 2];
        ds[i] = nearest(body, x, y, z, false);
        if (ds[i] < Infinity) close = true;
        if (ds[i] > 0.01 && inside(body, x, y, z)) inn++;
      }
      // nothing within 16 cm: how far, from a few of its points (the coarse search)
      if (!close) for (let i = 0; i < n; i += Math.max(1, Math.floor(n / 24))) ds[i] = nearest(body, pts[i * 3], pts[i * 3 + 1], pts[i * 3 + 2], true);
      const s = Array.from(ds).sort((a, c) => a - c);
      m.gap = cm(s[0]);
      m.gap2 = cm(s[Math.min(s.length - 1, Math.floor(s.length * 0.02))]);
      m.touch = Math.round(s.filter(d => d <= 0.02).length / n * 100) / 100;
      m.inside = Math.round(inn / n * 100) / 100;
      // how far the part stands over the car's highest point (a truck's hood on a hatchback)
      m.overTop = cm(b[4] - body.box[4]);
      // not in the car's outline at all: the part is beside, over or under the car
      m.apart = !(b[0] <= body.box[3] + 0.02 && b[3] >= body.box[0] - 0.02 && b[1] <= body.box[4] + 0.02 && b[4] >= body.box[1] - 0.02 && b[2] <= body.box[5] + 0.02 && b[5] >= body.box[2] - 0.02);
    }
    const mid = (b[0] + b[3]) / 2;
    if (part.home && !empty(part.home)) {
      const hm = (part.home[0] + part.home[3]) / 2;
      // a part made for the middle of its car: how far it is off the middle here (a part made for one side keeps its side)
      // (crossed over to the other side: how far it went)
      m.side = Math.abs(hm) <= 0.02 ? cm(Math.abs(mid)) : Math.sign(mid) === Math.sign(hm) ? 0 : cm(Math.abs(mid - hm));
    }
    if (own && own.box && !empty(own.box)) {
      const o = own.box, at = ATTACH[place];
      m.middle = cm(mid - (o[0] + o[3]) / 2);
      m.height = cm((b[1] + b[4]) / 2 - (o[1] + o[4]) / 2);
      m.low = cm(b[1] - o[1]);
      if (at) m.attach = cm(b[at[0] + 3 * at[1]] - o[at[0] + 3 * at[1]]);
      // 2.1.8: and on its outer side (a panel of another depth lines up with the car's own one there, or where it meets the car)
      if (at) m.outer = cm(b[at[0] + 3 * (1 - at[1])] - o[at[0] + 3 * (1 - at[1])]);
      m.size = [0, 1, 2].map(k => Math.round(((b[k + 3] - b[k]) / Math.max(1e-3, o[k + 3] - o[k]) - 1) * 100));
    }
    m.ms = Date.now() - t0;
    return m;
  }

  // ---- judge: fits / close / off / unknown, and why in words a user reads (keys of carfit.locales.js; n: centimetres)
  // close: past the limit by at most half of it (at least 2 cm more): the user may like it, the page says how far
  function judge(m) {
    if (!m) return {v: 'unknown', why: 'notChecked'};
    if (m.lost) return {v: 'off', why: 'noMount'};
    if (m.nothing || m.mountUnknown) return {v: 'unknown', why: 'notChecked'};
    const kind = m.kind === 'panel' && m.attach === undefined && m.middle === undefined ? 'panel' : m.kind;
    if (kind === 'wheel') return {v: 'fits', why: 'wheels'};
    if (kind === 'decal' || kind === 'cargo' || kind === 'setting') return {v: 'unknown', why: 'notChecked'};
    const L = limits(m.place, kind), bad = [];
    // below, gap: only one way counts (a part above the ground or touching is fine); the others both ways
    const test = (val, lim, why, n, one) => { if (val === undefined || lim === undefined || val === null) return; const a = one ? Math.max(0, val) : Math.abs(val); if (a > lim) bad.push({why, over: a - lim, close: a <= lim + Math.max(2, lim / 2), n: r1(n === undefined ? a : n)}); };
    test(m.below, L.below, 'underGround', m.below, true);
    // a panel (not the roof) that stands over the whole car is wrong whatever the car's own panel is
    if (kind === 'panel' && m.place !== 'roof' && m.overTop !== undefined) test(m.overTop, 5, 'tooHigh', m.overTop, true);
    if (kind === 'panel' && m.middle !== undefined) {
      test(m.middle, L.middle, 'toSide');
      test(m.height, L.height, m.height < 0 ? 'tooLow' : 'tooHigh');
      if (m.attach !== undefined) test(m.outer !== undefined && Math.abs(m.outer) < Math.abs(m.attach) ? m.outer : m.attach, L.attach, 'offAttach');
      // 2.1.8: more than half of it inside the rest of the car: it can not be seen, wherever the car's own one was
      if (m.inside !== undefined && m.inside > 0.5) bad.push({why: 'hidden', over: m.inside - 0.5, close: false, n: Math.round(m.inside * 100)});
    } else {
      const lim = kind === 'panel' ? Math.max(BASE.addon.inside, 0.25) : L.inside;      // a panel with no own one to compare: buried is buried
      if ((kind === 'addon' || kind === 'panel') && m.inside !== undefined && m.inside > lim) bad.push({why: 'hidden', over: m.inside - lim, close: false, n: Math.round(m.inside * 100)});
      test(m.side, L.side, 'toSide');
    }
    if (m.gap !== undefined) test(m.gap, L.gap, 'floats', m.gap, true);
    if (!bad.length) {
      if (kind === 'panel' && m.middle === undefined) return {v: 'unknown', why: 'noOwnPanel'};
      return {v: 'fits', why: 'fits'};
    }
    // the reason named: the first of these that is past its limit, a clear miss before a near one
    const RANK = ['underGround', 'hidden', 'toSide', 'tooLow', 'tooHigh', 'offAttach', 'floats'];
    bad.sort((a, b) => (a.close - b.close) || (RANK.indexOf(a.why) - RANK.indexOf(b.why)));
    const w = bad[0];
    return {v: bad.every(x => x.close) ? 'close' : 'off', why: w.why, n: w.n, all: bad.map(x => x.why)};
  }
  // the words of a verdict: T(key, {n}) from the page; without T the English ones
  const EN = {gunShows: 'You see all of it', gunPart: 'About {n}% of it is hidden inside', gunHidden: 'Hidden inside: you do not see it', fits: 'Fits this car', close: 'Close ({n} cm)', notChecked: 'Not checked yet', noMount: 'No mount point on this car: the game puts it in the middle of the car', tooMany: 'This car has too many parts. The game never wrote more than 211.', wheels: 'Fits your wheels',
    fitted: 'Fitted to this car in 3D', inGame: 'In the game: {why}',
    underGround: '{n} cm under the ground', apart: 'Not on the car', tooLow: '{n} cm too low', tooHigh: '{n} cm too high', toSide: '{n} cm to the side', offAttach: '{n} cm out of line',
    hidden: 'Hidden inside the car', floats: 'Floats {n} cm', noOwnPanel: 'Not checked yet', setting: 'Setting', damaged: 'Damaged part', noPlace: 'This car has no place for this part'};
  const gunSay = (j, tr) => (j.n <= 8 ? tr('gunShows') : j.n >= 92 ? tr('gunHidden') : tr('gunPart', {n: Math.round(j.n / 5) * 5}));
  function say(j, T) {
    const tr = (k, v) => { const s = T ? T('fit_' + k, v) : null; const t = s && s !== 'fit_' + k ? s : EN[k] || k; return String(t).replace(/\{(\w+)\}/g, (a, x) => (v && x in v ? v[x] : a)); };
    if (!j) return tr('notChecked');
    if (j.v === 'gun') return j.why === 'noMount' ? `${tr('noMount')} · ${gunSay(j, tr)}` : gunSay(j, tr);
    if (j.v === 'close') return tr('close', {n: j.n}) + (j.why ? ': ' + tr(j.why, {n: j.n}) : '');
    if (j.v === 'fits') return tr(j.why === 'wheels' ? 'wheels' : 'fits');
    return tr(j.why, {n: j.n});
  }

  // ---- the estimate before anything is loaded (engine/neon/car_geometry.json): where the part's joint goes from its own car to
  // this one, against where the place itself is on the two cars. geo: the file's {cars: {model: {g: ground, J: {joint: [x, y, z]},
  // P: {place: box}}}, est: {limit, below}} (cm). part: {donor: model hash, joints: [names it hangs on], place}.
  // -> {v: 'should' | 'off' | 'unknown', why, n}
  function estimate(geo, target, part) {
    const T = geo && geo.cars && geo.cars[target], D = geo && geo.cars && geo.cars[part.donor];
    if (!T || !D || !part.place) return {v: 'unknown', why: 'notChecked'};
    const pt = T.P && T.P[part.place], pd = D.P && D.P[part.place];
    const joints = (part.joints || []).filter(j => j !== 'chassis' && j !== 'bodyshell');
    let mv = [0, 0, 0];
    if (joints.length) {
      const j = joints.find(x => D.J[x] && T.J[x]);
      if (!j) {
        if (joints.some(x => D.J[x]) && joints.every(x => T.J[x] === undefined && LACKS && LACKS(target, x))) return {v: 'off', why: 'noMount'};
        return {v: 'unknown', why: 'notChecked'};
      }
      mv = [0, 1, 2].map(k => T.J[j][k] - D.J[j][k]);
    }
    if (!pt || !pd) return {v: 'unknown', why: 'notChecked'};
    const lim = (geo.est && geo.est.limit) || 5, low = (geo.est && geo.est.below) || 2;
    let err = 0;
    for (let i = 0; i < 6; i++) err = Math.max(err, Math.abs(pd[i] + mv[i % 3] - pt[i]));
    const below = Number.isFinite(T.g) ? T.g - (pd[1] + mv[1]) : -1;
    if (below > low) return {v: 'off', why: 'underGround', n: Math.round(below), err: Math.round(err)};
    if (err <= lim) return {v: 'should', why: 'fits', err: Math.round(err)};
    return {v: 'unknown', why: 'notChecked', err: Math.round(err)};
  }

  // ---- the list of a place for the page (careditor.js): first what really fits, then "Not checked yet (n)", then
  // "Does not fit this car (n)", "Damaged parts (n)", "Not shown in 3D (n)". items: [{w, place, own, drawn, damaged}] ;
  // known(w) -> a saved verdict {v, why, n} or null; est(w) -> estimate() or null; wheelsOk: wheel parts of this car's layout
  function groups(items, {known, est, kindOf: k = kindOf} = {}) {
    const g = {fits: [], unchecked: [], off: [], damaged: [], unseen: [], own: [], settings: []};
    for (const it of items) {
      if (it.damaged) { g.damaged.push(it); continue; }
      const kind = k(it.place, it.drawn !== false);
      if (it.own) { g.own.push(it); continue; }
      if (kind === 'setting') { (it.named === false ? g.unseen : g.settings).push(it); continue; }
      if (kind === 'wheel') { it.fit = {v: 'fits', why: 'wheels'}; g.fits.push(it); continue; }
      const j = (known && known(it.w)) || null;
      if (j && (j.v === 'fits')) { it.fit = j; g.fits.push(it); continue; }
      if (j && (j.v === 'off' || j.v === 'close')) { it.fit = j; g.off.push(it); continue; }
      const e = (est && est(it.w)) || null;
      if (e && e.v === 'off') { it.fit = e; g.off.push(it); continue; }
      it.fit = e && e.v === 'should' ? {v: 'should', why: 'fits'} : {v: 'unknown', why: 'notChecked'};
      g.unchecked.push(it);
    }
    // in "Not checked yet" the likely ones first; in "Does not fit" the nearest first
    g.unchecked.sort((a, b) => (b.fit.v === 'should') - (a.fit.v === 'should'));
    g.off.sort((a, b) => (a.fit.v === 'close' ? 0 : 1) - (b.fit.v === 'close' ? 0 : 1) || (a.fit.n || 99) - (b.fit.n || 99));
    return g;
  }
  // the next ones to try live with "Next one that fits": not damaged, not yet off, likely ones first, at most `most`
  function candidates(g, after = '', most = 12, back = false) {
    const list = [...g.unchecked];
    if (back) list.reverse();
    const at = list.findIndex(x => x.w === after);
    return (at >= 0 ? list.slice(at + 1).concat(list.slice(0, at)) : list).slice(0, most);
  }

  // ---- the whole build before Done: what the game may not keep, and parts of other cars that do not sit right
  // parts: [{w, place, own, fit: {v, why, n}}]; -> [{key, w?, place?, n?}] (keys of carfit.locales.js)
  const STICKERS = /^(46268fee|sticker|stickers_\w+)$/;
  function checkBuild(parts) {
    const out = [], by = new Map();
    for (const p of parts) { if (!by.has(p.place)) by.set(p.place, []); by.get(p.place).push(p); }
    for (const [place, l] of by) if (l.length > 1) out.push({key: 'twoInOne', place, n: l.length});
    const places = new Set(by.keys());
    if (places.has('roof_scoops') && [...places].some(p => /^roof_(attachments|accessories)$/.test(p))) out.push({key: 'roofBoxScoop'});
    for (const p of parts) {
      if (p.own) continue;
      if (STICKERS.test(p.place)) out.push({key: 'stickerDropped', w: p.w, place: p.place});
      else if (p.place === 'cargo') out.push({key: 'cargoDropped', w: p.w, place: p.place});
      else if (p.fit && (p.fit.v === 'off' || p.fit.v === 'close')) out.push({key: 'partOff', w: p.w, place: p.place, why: p.fit.why, n: p.fit.n});
      else if (!p.fit || p.fit.v === 'unknown' || p.fit.v === 'should') out.push({key: 'partUnchecked', w: p.w, place: p.place});
    }
    return out;
  }

  // ---- 2.1.8 Fit preview (Trial; the owner, 2026-12-18: "they try to fit all the parts on the cars ... a high car ... a four wheel,
  // and we put like a part, bumper of a small car, it goes under the four wheel"; every kind of part, from any car on any car, low
  // or high, wide or narrow). The save can not hold where a part sits: a car's record keeps only the words of its parts (tag 1:
  // a count and the words; 255 records of 20 saves read again on 2026-12-18, no number for a place, a size or a turn anywhere),
  // and the game puts each part where its own model data says. So this moves parts in the 3D view only, and the page says so:
  // "Preview: in the game it may sit differently". Each kind of place has its area on this car, the first one there is of: the
  // car's own part of that place, the panel it replaces, its measured box (car_geometry.json P), the body on the place's joints,
  // a region of the body (the front's low band, the top at the back, the roof ...). The part as its own car has it (not bent by
  // this car's joints) is made as big as one side of the area (the same scale on all three sides, at most a third more or a
  // quarter less), put on the area as its kind wants and moved until it touches the body; never under the ground.
  const BOTH = 0.12;                 // a part whose box reaches this far past the middle line on both sides is made for both sides
  const hkey = (a, b) => (a + 4096) * 8192 + (b + 4096);           // one number per cell, never two cells on one (up to 160 m out)
  // the body seen from its three sides (as prepBody's outline): [x: (y, z) -> [x min, x max], y: (z, x) -> [y min, y max], z: (x, y)
  // -> [z min, z max]], cells of HULL, every triangle sampled at HULL
  function hullOf(tris) {
    const H = [new Map(), new Map(), new Map()], n = tris.length / 9 | 0;
    const mark = (x, y, z) => {
      const c = [Math.floor(x / HULL), Math.floor(y / HULL), Math.floor(z / HULL)], v = [x, y, z];
      for (let ax = 0; ax < 3; ax++) { const q = hkey(c[(ax + 1) % 3], c[(ax + 2) % 3]), m = H[ax].get(q); if (!m) H[ax].set(q, [v[ax], v[ax]]); else { if (v[ax] < m[0]) m[0] = v[ax]; if (v[ax] > m[1]) m[1] = v[ax]; } }
    };
    for (let t = 0; t < n; t++) {
      const o = t * 9, A = [tris[o], tris[o + 1], tris[o + 2]], B = [tris[o + 3], tris[o + 4], tris[o + 5]], C = [tris[o + 6], tris[o + 7], tris[o + 8]];
      const len = Math.max(Math.hypot(B[0] - A[0], B[1] - A[1], B[2] - A[2]), Math.hypot(C[0] - A[0], C[1] - A[1], C[2] - A[2]), Math.hypot(C[0] - B[0], C[1] - B[1], C[2] - B[2]));
      const s = Math.min(40, Math.max(1, Math.ceil(len / HULL)));
      for (let i = 0; i <= s; i++) for (let j = 0; i + j <= s; j++) { const u = i / s, w = j / s, r = 1 - u - w; mark(r * A[0] + u * B[0] + w * C[0], r * A[1] + u * B[1] + w * C[1], r * A[2] + u * B[2] + w * C[2]); }
    }
    return H;
  }
  const cellAt = (H, ax, p) => { const c = [Math.floor(p[0] / HULL), Math.floor(p[1] / HULL), Math.floor(p[2] / HULL)]; return H[ax].get(hkey(c[(ax + 1) % 3], c[(ax + 2) % 3])) || null; };
  // the body along its length, in 5 cm slices: [top, bottom, x min, x max, top of the middle band (the middle 60 % of the width),
  // bottom of the sides (the outer fifths of the width)]
  const SLICE = 0.05;
  function profileOf(tris, box) {
    const n = Math.max(1, Math.ceil((box[5] - box[2]) / SLICE) + 1), P = Array.from({length: n}, () => [-Infinity, Infinity, Infinity, -Infinity, -Infinity, Infinity]);
    const cx = (box[0] + box[3]) / 2, band = (box[3] - box[0]) * 0.3, outer = (box[3] - box[0]) * 0.3;
    for (let i = 0; i < tris.length; i += 3) {
      const x = tris[i], y = tris[i + 1], z = tris[i + 2], s = P[Math.min(n - 1, Math.max(0, Math.floor((z - box[2]) / SLICE)))], d = Math.abs(x - cx);
      if (y > s[0]) s[0] = y; if (y < s[1]) s[1] = y; if (x < s[2]) s[2] = x; if (x > s[3]) s[3] = x; if (d <= band && y > s[4]) s[4] = y; if (d >= outer && y < s[5]) s[5] = y;
    }
    return P;
  }
  // what of this car the fit preview needs. tris: the body as shown (no wheels, no stickers), metres; bone(t) or bone[t]: the joint
  // a triangle hangs on; own {place: box}: the car's own part of each place (as its files have it); panels {place: box}: the body's
  // panel a part replaces; geoP: car_geometry.json P of this model (cm); wheels: the boxes of its wheels; ground: its tyres' lowest point
  // ground: its tyres' lowest point; joints {name: [x, y, z]}: where its joints are (metres)
  // the box of the triangles on each joint, and how many: {bones: Map(name -> box), count: Map(name -> n)}
  function bonesOf(tris, bone) {
    const n = tris.length / 9 | 0, bones = new Map(), count = new Map();
    for (let t = 0; t < n && bone; t++) {
      const name = typeof bone === 'function' ? bone(t) : bone[t];
      if (!name) continue;
      let b = bones.get(name); if (!b) { bones.set(name, b = box0()); count.set(name, 0); }
      count.set(name, count.get(name) + 1);
      for (let k = 0; k < 9; k += 3) { const o = t * 9 + k; for (let a = 0; a < 3; a++) { const v = tris[o + a]; if (v < b[a]) b[a] = v; if (v > b[a + 3]) b[a + 3] = v; } }
    }
    return {bones, count};
  }
  function target({tris, bone = null, own = {}, panels = {}, geoP = null, wheels = [], ground = null, joints = null} = {}) {
    const box = boxOf(tris), n = tris.length / 9 | 0, {bones, count} = bonesOf(tris, bone);
    const W = (wheels || []).filter(b => b && !empty(b)), mid = (box[2] + box[5]) / 2, zc = b => (b[2] + b[5]) / 2, avg = l => l.reduce((s, v) => s + v, 0) / l.length;
    const F = W.filter(b => zc(b) < mid), R = W.filter(b => zc(b) >= mid), L = box[5] - box[2];
    const axle = {f: F.length ? avg(F.map(zc)) : box[2] + 0.2 * L, r: R.length ? avg(R.map(zc)) : box[5] - 0.2 * L, R: W.length ? avg(W.map(b => (b[4] - b[1]) / 2)) : 0.33,
      track: W.length ? Math.max(...W.map(b => b[3])) - Math.min(...W.map(b => b[0])) : (box[3] - box[0]) * 0.9};
    const g = Number.isFinite(ground) ? ground : W.length ? Math.min(...W.map(b => b[1])) : box[1];
    return {box, H: n ? hullOf(tris) : [new Map(), new Map(), new Map()], P: profileOf(tris, box), bones, count, own: own || {}, panels: panels || {}, geoP: geoP || null, axle, ground: g, n, J: joints || {}};
  }
  // the slices of the profile between z0 and z1 -> {top, bot, x0, x1, mid, side}
  function slab(T, z0, z1) {
    const b = T.box, out = {top: -Infinity, bot: Infinity, x0: Infinity, x1: -Infinity, mid: -Infinity, side: Infinity};
    for (let i = Math.max(0, Math.floor((z0 - b[2]) / SLICE)); i <= Math.min(T.P.length - 1, Math.floor((z1 - b[2]) / SLICE)); i++) {
      const s = T.P[i]; if (s[0] > out.top) out.top = s[0]; if (s[1] < out.bot) out.bot = s[1]; if (s[2] < out.x0) out.x0 = s[2]; if (s[3] > out.x1) out.x1 = s[3]; if (s[4] > out.mid) out.mid = s[4]; if (s[5] < out.side) out.side = s[5];
    }
    return Number.isFinite(out.top) ? out : null;
  }
  // how wide the body is between heights y0..y1 and lengths z0..z1, from its outline seen from the side: [x min, x max] or null
  function sideAt(T, y0, y1, z0, z1) {
    let lo = Infinity, hi = -Infinity;
    for (let cy = Math.floor(y0 / HULL); cy <= Math.floor(y1 / HULL); cy++) for (let cz = Math.floor(z0 / HULL); cz <= Math.floor(z1 / HULL); cz++) { const m = T.H[0].get(hkey(cy, cz)); if (m) { if (m[0] < lo) lo = m[0]; if (m[1] > hi) hi = m[1]; } }
    return lo < hi ? [lo, hi] : null;
  }
  const boneBox = (T, re) => { let b = null; for (const [name, x] of T.bones) if (re.test(name) && (T.count.get(name) || 0) >= 20) { b = b || box0(); for (let i = 0; i < 3; i++) { b[i] = Math.min(b[i], x[i]); b[i + 3] = Math.max(b[i + 3], x[i + 3]); } } return b; };
  // regions of the body, for a place this car has nothing of: the front's and the back's low band (bumpers), the hood (up to the
  // windscreen), the top at the back (a boot lid, or the back of the roof on a car with a hatch), the roof, the sills between the
  // wheels, the room inside, behind the wheels
  const REGION = {
    front: T => { const b = T.box, z1 = b[2] + Math.min(0.55, 0.13 * (b[5] - b[2])), s = slab(T, b[2], z1); if (!s) return null; const lo = Math.max(s.bot, T.ground + 0.08); return [s.x0, lo, b[2], s.x1, lo + 0.55 * (s.top - lo), z1]; },
    rear: T => { const b = T.box, z0 = b[5] - Math.min(0.55, 0.13 * (b[5] - b[2])), s = slab(T, z0, b[5]); if (!s) return null; const lo = Math.max(s.bot, T.ground + 0.08); return [s.x0, lo, z0, s.x1, lo + 0.55 * (s.top - lo), b[5]]; },
    below: T => { const f = REGION.front(T); return f && [f[0] + 0.05, f[1] - 0.08, f[2], f[3] - 0.05, f[1] + 0.02, f[5]]; },
    belowRear: T => { const f = REGION.rear(T); return f && [f[0] + 0.05, f[1] - 0.08, f[2], f[3] - 0.05, f[1] + 0.02, f[5]]; },
    grille: T => { const f = REGION.front(T); return f && [f[0] + 0.25 * (f[3] - f[0]), f[1] + 0.45 * (f[4] - f[1]), f[2], f[3] - 0.25 * (f[3] - f[0]), f[4] + 0.08, f[5]]; },
    lights: T => { const f = REGION.front(T); return f && [f[0], f[4] - 0.08, f[2], f[3], f[4] + 0.12, f[5]]; },
    hood: T => {
      const b = T.box, a = T.axle, ws = boneBox(T, /^windscreen$/), z0 = b[2] + 0.05 * (b[5] - b[2]);
      const z1 = ws ? Math.max(z0 + 0.3, ws[2]) : Math.max(z0 + 0.3, a.f + 0.12 * (a.r - a.f));
      const s = slab(T, z0, z1); if (!s) return null;
      const w = s.x1 - s.x0; return [s.x0 + 0.1 * w, s.mid - 0.12, z0, s.x1 - 0.1 * w, s.mid, z1];
    },
    back: T => { const b = T.box, L = b[5] - b[2], z0 = b[5] - Math.max(0.35, 0.22 * L), s = slab(T, z0, b[5] - 0.02); if (!s) return null; const w = s.x1 - s.x0; return [s.x0 + 0.08 * w, s.mid - 0.1, z0, s.x1 - 0.08 * w, s.mid, b[5]]; },
    roof: T => {
      const b = T.box, L = b[5] - b[2], top = slab(T, b[2] + 0.2 * L, b[5] - 0.15 * L); if (!top) return null;
      let z0 = Infinity, z1 = -Infinity;
      T.P.forEach((s, i) => { const z = b[2] + (i + 0.5) * SLICE; if (s[4] >= top.mid - 0.08 && z > b[2] + 0.15 * L && z < b[5] - 0.1 * L) { z0 = Math.min(z0, z); z1 = Math.max(z1, z); } });
      const s = Number.isFinite(z0) && slab(T, z0, z1); if (!s) return null;
      return [s.x0 + 0.12 * (s.x1 - s.x0), top.mid - 0.06, z0, s.x1 - 0.12 * (s.x1 - s.x0), top.mid, z1];          // narrower than the body at the mirrors
    },
    sill: T => {
      const a = T.axle, z0 = a.f + a.R * 1.1, z1 = a.r - a.R * 1.1; if (!(z1 > z0 + 0.2)) return null;
      const s = slab(T, z0, z1); if (!s) return null;
      const y = Number.isFinite(s.side) ? s.side : s.bot, w = sideAt(T, y, y + 0.16, z0, z1) || [s.x0, s.x1];
      return [w[0], y - 0.1, z0, w[1], y + 0.06, z1];
    },
    cabin: T => { const a = T.axle, s = slab(T, a.f, a.r), wb = a.r - a.f; if (!s) return null; const w = s.x1 - s.x0; return [s.x0 + 0.18 * w, s.bot + 0.15, a.f + 0.15 * wb, s.x1 - 0.18 * w, s.top - 0.15, a.r - 0.1 * wb]; },
    wheelsF: T => { const a = T.axle; return [-a.track / 2 - 0.03, T.ground + 0.03, a.f + a.R * 0.9, a.track / 2 + 0.03, T.ground + 0.03 + a.R * 1.2, a.f + a.R * 1.25]; },
    wheelsR: T => { const a = T.axle; return [-a.track / 2 - 0.03, T.ground + 0.03, a.r + a.R * 0.9, a.track / 2 + 0.03, T.ground + 0.03 + a.R * 1.2, a.r + a.R * 1.25]; },
    body: T => T.box.slice(),
  };
  // the rules of the places. area: where to look, in order (own, panel, geo, bones:<joints>, a REGION); size: the side of the area
  // the part is made as big as (x, y, z; 0: its own size); one: the same for a part of one side (x is no measure then); fill: sides
  // that follow the area too, at most a quarter more or less than the first (a bumper as high as the car's own); at, per side x, y,
  // z: c the middle, lo / hi the area's low / high side, on the part's low side on the area's high side (on top of it, behind it),
  // under its high side on the area's low side (under it, in front of it), out its own side of the area, keep where the game puts
  // it (inside the area); atExact: the same where the area is the car's own spot; touch: then moved down / up / back (towards the
  // back) / fwd / in until it meets the body, or out of it by the shortest way; loose: touch only where the area is not exact
  const R = (re, o) => [re, Object.assign({k: [0.7, 1.45]}, o)];
  const PANEL_AREA = j => ['own', 'panel', 'geo', 'bones:' + j];
  const FITS = [
    R(/^bumper_f$/, {name: 'bumperF', area: [...PANEL_AREA('bumper_f'), 'front'], size: 'x', fill: 'y', at: ['c', 'c', 'lo'], touch: 'back', loose: true, face: 'back'}),
    R(/^bumper_r$/, {name: 'bumperR', area: [...PANEL_AREA('bumper_r'), 'rear'], size: 'x', fill: 'y', at: ['c', 'c', 'hi'], touch: 'fwd', loose: true, face: 'fwd'}),
    R(/^bonnet$/, {name: 'hood', area: [...PANEL_AREA('bonnet'), 'hood'], size: 'x', fill: 'yz', at: ['c', 'hi', 'c'], touch: 'down', loose: true}),
    R(/^boot$/, {name: 'boot', area: [...PANEL_AREA('boot|boot_2|tailgate'), 'back'], size: 'x', fill: 'y', at: ['c', 'hi', 'hi'], touch: 'down', loose: true}),
    R(/^roof$/, {name: 'roof', area: [...PANEL_AREA('roof'), 'roof'], size: 'x', fill: 'z', at: ['c', 'hi', 'c'], touch: 'down', loose: true}),
    R(/^grill$/, {name: 'grille', area: [...PANEL_AREA('grill|grille'), 'grille'], size: 'x', fill: 'y', at: ['c', 'c', 'c'], touch: 'back', loose: true}),
    R(/^(headlights|lights_front)$/, {name: 'lights', area: [...PANEL_AREA('headlight_l|headlight_r'), 'lights'], size: 'x', one: 0, at: ['out', 'c', 'lo'], touch: 'back', loose: true}),
    R(/^wing_l$/, {name: 'wing', area: [...PANEL_AREA('wing_lf|wing_l'), 'body'], size: 'z', fill: 'y', at: ['c', 'c', 'c'], touch: 'in', loose: true}),
    R(/^wing_r$/, {name: 'wing', area: [...PANEL_AREA('wing_rf|wing_r'), 'body'], size: 'z', fill: 'y', at: ['c', 'c', 'c'], touch: 'in', loose: true}),
    R(/^(wings|arch_covers|body_kit|main_trim)$/, {name: 'wide', area: [...PANEL_AREA('wing_lf|wing_rf|wing_l|wing_r'), 'body'], size: 'x', fill: 'z', at: ['c', 'c', 'c'], touch: 'out'}),
    R(/^doors(_front|_rear)?$/, {name: 'doors', area: [...PANEL_AREA('door_dside_f|door_pside_f|door_dside_r|door_pside_r'), 'body'], size: 'x', one: 'z', fill: 'y', at: ['out', 'c', 'c']}),
    R(/^windows$/, {name: 'windows', area: [...PANEL_AREA('windscreen|windscreen_r|window_lf|window_rf|window_lr|window_rr'), 'body'], size: 'x', fill: 'yz', at: ['c', 'c', 'c']}),
    R(/^(skirts|sidesteps|sidestep_[lr]|curbfeelers|skirt_splitter)$/, {name: 'skirts', area: ['own', 'geo', 'bones:skirt_l|skirt_r', 'sill'], size: 'x', one: 'z', fill: 'z', k: [0.6, 1.7], at: ['out', 'hi', 'c'], touch: 'in'}),
    R(/^(splitter|bumper_f_canards)$/, {name: 'splitter', area: ['own', 'geo', 'bones:splitter_f|splitter', 'below'], size: 'x', at: ['c', 'hi', 'lo'], touch: 'up'}),
    R(/^diffuser$/, {name: 'diffuser', area: ['own', 'geo', 'bones:splitter_r|diffuser', 'belowRear'], size: 'x', at: ['c', 'hi', 'hi'], touch: 'up'}),
    R(/^skidplate$/, {name: 'skid', area: ['own', 'geo', 'below'], size: 'x', at: ['c', 'hi', 'lo'], touch: 'up'}),
    R(/^(spoiler|boot_lip_spoiler)$/, {name: 'spoiler', area: ['own', 'geo', 'bones:spoiler|mod_spoiler_attach|boot|boot_2|tailgate', 'back'], size: 'x', one: 0, k: [0.7, 1.3], at: ['c', 'on', 'hi'], touch: 'down', half: 'rear'}),
    R(/^roof_spoiler$/, {name: 'roofSpoiler', area: ['own', 'geo', 'roof'], size: 'x', at: ['c', 'on', 'hi'], touch: 'down'}),
    R(/^(roof_attachments|roof_accessories|roof_extras)$/, {name: 'rack', area: ['own', 'geo', 'roof'], size: 'x', one: 0, at: ['c', 'on', 'c'], touch: 'down'}),
    R(/^(lights_roof|sirens_roof|searchlight|roof_scoops|aerials)$/, {name: 'onRoof', area: ['own', 'geo', 'roof'], size: 0, at: ['keep', 'on', 'keep'], touch: 'down'}),
    R(/^(intakes|bonnet_accessories|bonnet_catches)$/, {name: 'onHood', area: ['own', 'geo', 'hood'], size: 0, at: ['keep', 'on', 'keep'], touch: 'down'}),
    // a blower or a scoop through the hood: where it stood over its own car's hood joint, over this car's (else on the hood)
    R(/^induction$/, {name: 'throughHood', area: ['own', 'geo', 'hood'], size: 0, ref: ['bonnet', 'engine', 'engineblock'], at: ['keep', 'on', 'keep'], atRef: ['keep', 'ref', 'ref'], touch: 'down', touchRef: 'out'}),
    R(/^exhaust$/, {name: 'exhaust', area: ['own', 'geo', 'rear'], size: 0, at: ['keep', 'lo', 'hi'], atExact: ['c', 'lo', 'hi'], touch: 'up', narrow: true}),
    R(/^(bullbars|towing_front|bumper_f_accessories|sirens_ext|sirens_ext_bumper_f|sirens_ext_grill)$/, {name: 'bullbar', area: ['own', 'geo', 'bones:bumper_f', 'front'], size: 'x', at: ['c', 'c', 'under'], touch: 'back', face: 'back'}),
    R(/^(towing|bumper_r_accessories|wheelie_bar|drag_chute)$/, {name: 'tow', area: ['own', 'geo', 'bones:bumper_r', 'rear'], size: 0, at: ['c', 'lo', 'on'], touch: ['fwd', 'up']}),
    R(/^(truckbed|truckbed_accessories|truckbed_extras|lights_truckbed|spare_wheels|utility|fuel_tank|boot_accessories|boot_catches|interior_boot)$/, {name: 'bed', area: ['own', 'geo', 'bones:mod_bed_attach|boot|tailgate', 'back'], size: 'x', one: 0, at: ['c', 'on', 'keep'], touch: 'down'}),
    R(/^mudflaps_f$/, {name: 'flaps', area: ['own', 'geo', 'wheelsF'], size: 'x', at: ['c', 'lo', 'c'], touch: 'up'}),
    R(/^mudflaps_r$/, {name: 'flaps', area: ['own', 'geo', 'wheelsR'], size: 'x', at: ['c', 'lo', 'c'], touch: 'up'}),
    R(/^wing_mirrors$/, {name: 'mirrors', area: ['own', 'geo', 'bones:mirror_l|mirror_r'], size: 'x', one: 0, at: ['out', 'c', 'c'], touch: 'out'}),
    R(/^steering$/, {name: 'steering', area: ['own', 'geo', 'bones:steeringwheel|steering'], size: 0, at: ['c', 'c', 'c'], inside: true}),
    R(/^(seat_lf|seat_rf|seats)$/, {name: 'seats', area: ['own', 'geo', 'bones:seat_base_lf|seat_base_rf|seat_dside_f|seat_pside_f|seat_back_lf|seat_back_rf', 'cabin'], size: 0, at: ['keep', 'lo', 'keep'], inside: true}),
    R(/^(interior\w*|doorcard|plaques|interior_shifter_\w+)$/, {name: 'inside', area: ['own', 'geo'], size: 0, at: ['keep', 'keep', 'keep'], inside: true}),
    R(/^(badges|sign_mesh|flag|aerial_mounts)$/, {name: 'small', area: ['own', 'geo', 'body'], size: 0, at: ['keep', 'keep', 'keep'], touch: 'stick', k: [1, 1]}),
  ];
  const GENERIC = {name: 'onBody', area: ['own', 'geo', 'body'], size: 0, at: ['keep', 'keep', 'keep'], touch: 'stick', k: [1, 1]};
  const fitRule = place => { const x = FITS.find(([re]) => re.test(place || '')); return x ? x[1] : GENERIC; };
  const big = b => !empty(b) && [0, 1, 2].filter(i => b[i + 3] - b[i] >= 0.02).length >= 2;
  function areaOf(T, place, rule) {
    for (const src of rule.area) {
      let b = null;
      if (src === 'own') b = T.own[place] || null;
      else if (src === 'panel') b = T.panels[place] || null;
      else if (src === 'geo') b = T.geoP && Array.isArray(T.geoP[place]) && T.geoP[place].length === 6 ? T.geoP[place].map(v => v / 100) : null;
      else if (src.startsWith('bones:')) b = boneBox(T, new RegExp('^(' + src.slice(6) + ')$'));
      // 2.1.8: joints in the wrong half of the car are not the place (the boot of a car with its engine behind the seats is in
      // front: a wing goes at the back all the same)
      if (b && rule.half && src.startsWith('bones:') && ((b[2] + b[5]) / 2 < (T.box[2] + T.box[5]) / 2) !== (rule.half === 'front')) b = null;
      else if (REGION[src]) b = REGION[src](T);
      if (b && big(b)) return {box: b, from: src.startsWith('bones:') ? 'bones' : REGION[src] ? 'region' : src, exact: src === 'own' || src === 'panel' || src === 'geo'};
    }
    return null;
  }
  // inside the body seen from all three sides (the outline of hullOf)
  const within = (T, p) => { for (let ax = 0; ax < 3; ax++) { const c = cellAt(T.H, ax, p); if (!c || p[ax] < c[0] + 0.01 || p[ax] > c[1] - 0.01) return false; } return true; };
  const insideShare = (T, pts, k, t) => { const p = [0, 0, 0], n = pts.length / 3 | 0; let m = 0; for (let i = 0; i < n; i++) { for (let a = 0; a < 3; a++) p[a] = pts[i * 3 + a] * k[a] + t[a]; if (within(T, p)) m++; } return n ? m / n : 0; };
  // how far to move a part along one side until its nearest point meets the body (m), null when the body is not there. out: the
  // shortest way out of the body when a quarter of it or more is buried (up to 60 cm, 2 cm a step)
  function touch(T, pts, k, t, dir) {
    if (Array.isArray(dir)) { for (const d of dir) { const r = touch(T, pts, k, t, d); if (r) return r; } return null; }
    if (dir === 'stick') {
      const o = touch(T, pts, k, t, 'out');
      if (o) return o;
      let best = null;
      for (const d of ['down', 'up', 'back', 'fwd', 'in']) { const r = touch(T, pts, k, t, d); if (r && (!best || Math.abs(r.d) < Math.abs(best.d))) best = r; }
      return best && Math.abs(best.d) > 0.012 ? best : null;
    }
    if (dir === 'out') {
      if (insideShare(T, pts, k, t) < 0.25) return null;
      for (let d = 0.02; d <= 0.6; d += 0.02) for (const [ax, s] of [[1, 1], [0, -1], [0, 1], [2, -1], [2, 1], [1, -1]]) { const u = t.slice(); u[ax] += s * d; if (insideShare(T, pts, k, u) < 0.1) return {ax, d: s * d}; }
      return null;
    }
    const ax = dir === 'down' || dir === 'up' ? 1 : dir === 'in' ? 0 : 2, p = [0, 0, 0], n = pts.length / 3 | 0;
    let best = Infinity, sideSum = 0;
    for (let i = 0; i < n; i++) sideSum += pts[i * 3] * k[0] + t[0];
    const left = sideSum / Math.max(1, n) < (T.box[0] + T.box[3]) / 2, gaps = [];
    if (dir === 'in') { let x0 = Infinity, x1 = -Infinity; for (let i = 0; i < n; i++) { const x = pts[i * 3] * k[0] + t[0]; x0 = Math.min(x0, x); x1 = Math.max(x1, x); } if (x0 < (T.box[0] + T.box[3]) / 2 - BOTH && x1 > (T.box[0] + T.box[3]) / 2 + BOTH) return null; }
    for (let i = 0; i < n; i++) {
      for (let a = 0; a < 3; a++) p[a] = pts[i * 3 + a] * k[a] + t[a];
      const c = cellAt(T.H, ax, p); if (!c) continue;
      gaps.push(dir === 'down' ? p[1] - c[1] : dir === 'up' ? c[0] - p[1] : dir === 'back' ? c[0] - p[2] : dir === 'fwd' ? p[2] - c[1] : left ? c[0] - p[0] : p[0] - c[1]);
    }
    // parts hug the body: the 3rd lowest gap in a hundred, not the lowest one (a leg or a lip that goes into the panel)
    gaps.sort((x, y) => x - y);
    best = gaps.length >= 30 ? gaps[Math.floor(gaps.length * 0.03)] : gaps.length ? gaps[0] : Infinity;
    if (!Number.isFinite(best) || Math.abs(best) > 1.6) return null;
    const sign = dir === 'down' || dir === 'fwd' || (dir === 'in' && !left) ? -1 : 1;
    return {ax, d: sign * (best - 0.004)};
  }
  // how wide the body is where a part meets it from the back (fwd) or the front (back): the cells of the outline seen from behind
  // (x, y -> z min .. z max) at the part's heights that reach the part's near side (within 6 cm), widest left to right; null if none
  function faceWidth(T, pts, k, t, dir) {
    let y0 = Infinity, y1 = -Infinity, z0 = Infinity, z1 = -Infinity;
    for (let i = 0; i < pts.length; i += 3) { const y = pts[i + 1] * k[1] + t[1], z = pts[i + 2] * k[2] + t[2]; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
    let lo = Infinity, hi = -Infinity;
    for (const [key, m] of T.H[2]) {
      const cy = key % 8192 - 4096, y = (cy + 0.5) * HULL;
      if (y < y0 || y > y1) continue;
      if (dir === 'fwd' ? m[1] < z0 - 0.06 : m[0] > z1 + 0.06) continue;
      const x = (Math.floor(key / 8192) - 4096 + 0.5) * HULL;
      if (x < lo) lo = x; if (x > hi) hi = x;
    }
    return hi > lo ? hi - lo + HULL : null;
  }
  // part: {place, box: its box as its own car has it, pts: its points so, game: its box where the game's rule puts it on this car}
  // -> {k: [x, y, z] scale, t: [x, y, z] (a point p of the part goes to p * k + t), rule, from: where the area came from, area} or null
  function fitPart(part, T) {
    const rule = fitRule(part.place), P = part.box;
    if (!T || !P || empty(P)) return null;
    const A = areaOf(T, part.place, rule), sym = P[0] < -BOTH && P[3] > BOTH, side = (P[0] + P[3]) / 2 < 0 ? -1 : 1;
    const sz = (b, i) => b[i + 3] - b[i], clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v)), mid = (T.box[0] + T.box[3]) / 2;
    // a part of one side keeps its side: an area of the other side only is mirrored over to it
    let a = A && A.box;
    const centred = Math.abs((P[0] + P[3]) / 2) < 0.04;
    if (a && !sym && !centred && ((a[0] + a[3]) / 2 - mid) * side < 0 && (side < 0 ? a[0] > mid - BOTH : a[3] < mid + BOTH)) a = [2 * mid - a[3], a[1], a[2], 2 * mid - a[0], a[4], a[5]];
    // the joint the part stood by on its own car (rule.ref) and the same joint here: where it goes by them
    const refJ = (rule.ref || []).find(j => part.joints && part.joints[j] && T.J[j]), dJ = refJ ? [0, 1, 2].map(i => T.J[refJ][i] - part.joints[refJ][i]) : null;
    const by = sym || rule.one === undefined ? rule.size : rule.one, ax = by ? 'xyz'.indexOf(by) : -1;
    const c = [0, 1, 2].map(i => (P[i] + P[i + 3]) / 2), G = part.game && !empty(part.game) ? part.game : P;
    const how = (dJ && rule.atRef) || (A && A.exact && rule.atExact) || rule.at;
    // the scale (k1 on the side the rule measures, the fill sides as near the area's as a quarter more or less allows) and where
    // the part goes on the area for it
    const place = k1 => {
      const k = [k1, k1, k1];
      if (a && ax >= 0) for (const f of rule.fill || '') { const i = 'xyz'.indexOf(f); if (i >= 0 && i !== ax && (sym || f !== 'x')) k[i] = clamp(sz(a, i) / Math.max(0.03, sz(P, i)), k1 * 0.8, k1 * 1.25); }
      const h = [0, 1, 2].map(i => sz(P, i) * k[i] / 2), at = [0, 0, 0];
      for (let i = 0; i < 3; i++) {
        let m = (G[i] + G[i + 3]) / 2;
        const w = how[i];
        if (w === 'ref' && dJ) m = c[i] + dJ[i];
        else if (i === 0 && centred) m = mid;                            // a part made for the middle of its car: the middle here
        else if (a) {
          if (w === 'c') m = i === 0 && !sym && !centred && Math.abs((a[0] + a[3]) / 2 - mid) < 0.15 ? mid + c[0] * k[0] : (a[i] + a[i + 3]) / 2;
          else if (w === 'lo') m = a[i] + h[i];
          else if (w === 'hi') m = a[i + 3] - h[i];
          else if (w === 'on') m = a[i + 3] + h[i];
          else if (w === 'under') m = a[i] - h[i];
          else if (w === 'out') m = sym ? (a[i] + a[i + 3]) / 2 : side < 0 ? a[i] + h[i] : a[i + 3] - h[i];
          else if (w === 'keep') m = sz(a, i) > 2 * h[i] ? clamp(m, a[i] + h[i], a[i + 3] - h[i]) : (a[i] + a[i + 3]) / 2;
        }
        at[i] = m;
      }
      return {k, t: [0, 1, 2].map(i => at[i] - c[i] * k[i])};
    };
    let k1 = 1;
    if (a && ax >= 0) k1 = clamp(sz(a, ax) / Math.max(0.05, sz(P, ax)), rule.k[0], rule.k[1]);
    // 2.1.8: a part for both sides that keeps its own size (exhausts): no wider than its area here, the same scale on all sides
    else if (a && rule.narrow && sym && sz(P, 0) > sz(a, 0)) k1 = Math.max(0.6, sz(a, 0) / Math.max(0.05, sz(P, 0)));
    let {k, t} = place(k1);
    const pts = part.pts && part.pts.length ? thin(part.pts, 400) : null;
    // 2.1.8 (the lead, 2026-12-18: "rear bumper ON the rear, touching the body, centred, right height and width"): a part that meets
    // a face of the body (a bumper, bull bars) where the area is not this car's own part: no wider than the body is where the part
    // meets it (a straight part of a boxy car does not stand out past the round corners of another car), its other sides with it
    if (rule.face && a && sym && pts && ax === 0 && !(A && A.from === 'own')) {
      const fw = faceWidth(T, pts, k, t, rule.face);
      if (fw && fw < sz(P, 0) * k[0]) ({k, t} = place(Math.max(k1 * 0.6, fw / Math.max(0.05, sz(P, 0)))));
    }
    const tw = (dJ && rule.touchRef) || rule.touch;
    if (tw && pts && (a || dJ) && !(rule.loose && A && A.exact)) { const d = touch(T, pts, k, t, tw); if (d) t[d.ax] += d.d; }
    if (!rule.inside && Number.isFinite(T.ground)) {
      let low = Infinity;
      if (pts) for (let i = 1; i < pts.length; i += 3) low = Math.min(low, pts[i] * k[1] + t[1]); else low = P[1] * k[1] + t[1];
      if (low < T.ground + 0.01) t[1] += T.ground + 0.01 - low;
    }
    const r3 = v => Math.round(v * 1000) / 1000;
    return {k: k.map(r3), t, rule: rule.name, from: dJ ? 'joint' : A ? A.from : 'game', area: a || null};
  }
  // the points of a part moved by fitPart's answer
  function fitApply(pts, f) { const out = new Float32Array(pts.length); for (let i = 0; i < pts.length; i += 3) for (let a = 0; a < 3; a++) out[i + a] = pts[i + a] * f.k[a] + f.t[a]; return out; }
  // which of two verdicts is better: fits, then close, then not checked, then off (and nearer before farther)
  const RANKV = {fits: 0, should: 0, close: 1, unknown: 2, off: 3};
  const better = (a, b) => (RANKV[a.v] ?? 2) - (RANKV[b.v] ?? 2) || (a.n || 0) - (b.n || 0);

  // ---- the page's side: the numbers file, verdicts kept on this PC, the words, the chip over the 3D car, "Next one that fits"
  const api = {PANEL_BONES, kindOf, limits, setRules, rules: () => RULES, boxOf, prepBody, nearest, inside, thin, measure, judge, say, estimate, groups, candidates, checkBuild, d2tri, ATTACH, EN, geo: null,
    target, bonesOf, areaOf, fitRule, fitPart, fitApply, better, FITS, REGION};
  function joaat(s) {
    let h = 0;
    const b = typeof TextEncoder !== 'undefined' ? new TextEncoder().encode(String(s).toLowerCase()) : Buffer.from(String(s).toLowerCase(), 'utf8');
    for (const c of b) { h = (h + c) >>> 0; h = (h + (h << 10)) >>> 0; h = (h ^ (h >>> 6)) >>> 0; }
    h = (h + (h << 3)) >>> 0; h = (h ^ (h >>> 11)) >>> 0; return ((h + (h << 15)) >>> 0).toString(16).padStart(8, '0');
  }
  api.joaat = joaat;
  // the body triangles a part of another car in slot sl replaces (ui/car3d.js filesFor -> hidePanels): the car's own option of that
  // slot that hides least says which: its hides_partly nodes, and of them the triangles on the joints hdcar.hides names. An option
  // with hides_partly but no hdcar.hides joints says nothing (2026-12-16 join, review of cars-fit item 3: it gave whole body nodes
  // with no joint filter, the '50 Hermes lost 52.8 % of its body for its own induction 3838e34c). With no such option: the body's
  // triangles on the panel's own joint (PANEL_BONES). hd: the HD body, whose node names are others.
  // -> {slot, nodes: Set | null, any, whole: Set, bones: Set(joint hash)}
  api.panelOf = (v, sl, w, partly, hd) => {
    const name = (v.slotNames || {})[sl] || sl, mods = v.mods || {}, one = x => {
      const hp = (partly || {})[x] || [], b = ((v.hdcar || {}).hides || {})[x] || [];
      return {slot: name, nodes: hd ? null : new Set(hp.map(n => String(n).replace(/[[\].:/]/g, ''))), any: !!hd && b.length > 0, whole: new Set(), bones: new Set(b), n: hp.length + b.length, has: b.length};
    };
    if (w && mods[w] && mods[w].slot === sl) { const o = one(w); if (o.has) return o; }
    const c = Object.keys(mods).filter(x => mods[x].slot === sl).map(one).filter(o => o.has).sort((a, b) => a.n - b.n);
    if (c[0]) return c[0];
    const pb = PANEL_BONES[name] || [];
    return {slot: name, nodes: null, any: pb.length > 0, whole: new Set(), bones: new Set(pb.map(joaat))};
  };
  // geo: engine/neon/car_geometry.json as the engine sends it (/api/careditor geo), or null
  api.setGeo = g => {
    api.geo = g && g.cars ? g : null;
    if (api.geo) { setRules(g.rules); api.jointOf = new Map(); for (const c of Object.values(g.cars)) for (const n of Object.keys(c.J || {})) api.jointOf.set(joaat(n), n); }
    return api.geo;
  };
  // the joints a model is known to have (Save Garage garagepartswap SKELETON: model -> bit mask over BONES): does it lack one?
  let SKEL = null;
  api.setSkeleton = (bones, bonehash) => { SKEL = bones && bonehash ? {bones, index: new Map(bonehash.map((h, i) => [h, i]))} : null; };
  api.lacks = LACKS = (hash, name) => {
    const s = SKEL && SKEL.bones[hash], i = SKEL && SKEL.index.get(joaat(name));
    if (!s || i === undefined) return false;
    return ((BigInt('0x' + s) >> BigInt(i)) & 1n) === 0n;
  };
  const CODES = ['unknown', 'fits', 'close', 'off'], WHYS = Object.keys(EN);
  // what is known of a part on a car: a live check on this PC first, then the measured verdict of the file, else null
  const KEY = 'astra.carfit.v1';
  let kept = null;
  const store = () => { try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch { return null; } };
  function keptAll() { if (!kept) { try { kept = JSON.parse((store() && store().getItem(KEY)) || '{}') || {}; } catch { kept = {}; } } return kept; }
  const version = () => (api.geo && (api.geo.made + '/' + Object.keys(api.geo.cars).length)) || '-';
  api.remember = (hash, w, j) => {
    if (!hash || !w || !j || j.v === 'unknown') return;
    const all = keptAll();
    if (all._v !== version()) { for (const k of Object.keys(all)) delete all[k]; all._v = version(); }
    const o = all[hash] ||= {};
    o[w] = [j.v, j.why || '', j.n || 0];
    const cars = Object.keys(all);
    if (cars.length > 300) delete all[cars.find(c => c !== '_v')];
    try { store() && store().setItem(KEY, JSON.stringify(all)); } catch { /* full: kept for this visit */ }
  };
  api.verdict = (hash, w) => {
    const all = keptAll(), k = all._v === version() ? (all[hash] || {})[w] : null;
    if (k) return {v: k[0], why: k[1], n: k[2], live: true};
    const g = api.geo && api.geo.V && (api.geo.V[hash] || {})[w];
    if (g === 1) return {v: 'fits', why: 'fits'};
    if (Array.isArray(g)) return {v: CODES[g[0]] || 'unknown', why: WHYS[g[1]] || 'notChecked', n: g[2]};
    return null;
  };
  // the estimate of a part no check has seen on this car: its measured donor and joints, else the car it was made for (model) and
  // its mount points (joint hashes, garagepartswap) -> estimate()
  api.estimateFor = (hash, w, place, {model, joints} = {}) => {
    const g = api.geo;
    if (!g) return null;
    const p = g.parts && g.parts[w];
    const names = p ? p[2] : (joints || []).map(h => api.jointOf.get(h)).filter(Boolean);
    return estimate(g, hash, {donor: p ? p[0] : model, joints: names, place: p ? p[1] : place});
  };
  // the words: carfit.locales.js (CARFIT_COPY) in the page's language, English without it
  api.T = lang => (k, v) => { const all = (typeof window !== 'undefined' && window.CARFIT_COPY) || {}, s = (all[lang] || {})[k] ?? (all.en || {})[k] ?? EN[k.replace(/^fit_/, '')] ?? k; return v ? String(s).replace(/\{(\w+)\}/g, (m, x) => (x in v ? v[x] : m)) : s; };
  api.text = (j, lang) => say(j, api.T(lang));
  // "Next one that fits" / "Previous": tries the next candidates on the car one after the other (tryOn(w) puts it on the 3D car and
  // resolves with its verdict when the stage has checked it), at most 12 a press, and stops at the first that really fits.
  // -> {w: the one that fits or '', tried: [{w, j}]}
  api.next = async (g, {after = '', back = false, most = 12, tryOn, stop} = {}) => {
    const tried = [];
    for (const it of candidates(g, after, most, back)) {
      if (stop && stop()) break;
      let j = null;
      try { j = await tryOn(it.w); } catch { j = null; }
      tried.push({w: it.w, j});
      if (j && j.v === 'fits') return {w: it.w, tried};
    }
    return {w: '', tried};
  };
  // the same rule as engine/car_editor.py has_place and _shape: a part with a shape on the body goes only where this model has that
  // place. d: {cars: {model: {place: [word]}}, draws: Set, more, placesOf, kept, base, handlingPlaces} (the page's /api/careditor)
  const WHEELISH = /^(rims|tyres|brakediscs|calipers|lights_rims)(_front|_rear)?$/;
  // engine/car_editor.py may() for a part of another model, the same answers: '' or 'not_foreign', 'police_kit', 'own_only',
  // 'no_place', 'too_many'. d as placeOk plus {proven: [place], neverForeign: pattern, policeKit: {kit word: place}, maxWords}; n: the
  // parts on the car now (other places); held: the words on the car now (2026-12-16 join: the police kit is a set of WORDS, Save
  // Garage's police markers and roof light bars; a car that holds one keeps it, another model's one never goes on)
  const keptHas = (d, hash, w) => { const m = (d.base || {})[hash] || hash; for (const s of [(d.kept || {})[hash] || '', (d.kept || {})[m] || '']) for (let i = 0; i < s.length; i += 8) if (s.slice(i, i + 8) === w) return true; return false; };
  const familyMemo = new Map();
  const family = (d, hash, place, w) => {
    const m = (d.base || {})[hash] || hash, key = m + place + w;
    if (familyMemo.has(key)) return familyMemo.get(key);
    const mine = new Set(((d.cars || {})[m] || {})[place] || []);
    let ok = false;
    if (mine.size) for (const [h, o] of Object.entries(d.cars || {})) if (h !== m && (o[place] || []).includes(w) && (o[place] || []).some(x => mine.has(x))) { ok = true; break; }
    familyMemo.set(key, ok);
    return ok;
  };
  // lift (2.1.8 Any part on any car, Trial: the user says yes to the warning for this part): own_only and no_place go, as in the
  // engine's may(anyway=True); the police kit, another model's body and too many parts stay
  api.why = (d, hash, place, w, n = 0, held = [], lift = false) => {
    if (!d || !place) return '';
    const kit = d.policeKit && !Array.isArray(d.policeKit) ? d.policeKit : {};
    if ((held || []).some(x => x !== w && kit[x] === place)) return 'police_kit';
    if (d.neverForeign && new RegExp(d.neverForeign).test(place)) return 'not_foreign';
    if (kit[w]) return 'police_kit';
    if (!lift && d.proven && !d.proven.includes(place) && !keptHas(d, hash, w) && !family(d, hash, place, w)) return 'own_only';
    if (!lift && !api.placeOk(d, hash, place, w)) return 'no_place';
    if (d.maxWords && n + 1 > d.maxWords) return 'too_many';
    return '';
  };
  api.placeOk = (d, hash, place, w) => {
    if (!d || !place) return true;
    const hp = d.handlingPlaces || [];
    if (WHEELISH.test(place) || hp.includes(place)) return true;
    if (d.shapePlaces ? !d.shapePlaces.includes(place) : !(d.draws && d.draws.has(w))) return true;
    const m = (d.base || {})[hash] || hash;
    if ((d.cars[m] || {})[place] || ((d.more || {})[m] || {})[place] || ((d.placesOf || {})[m] || []).includes(place)) return true;
    return keptHas(d, hash, w);
  };
  // the list of one place for the page, in its groups (groups()): d as for placeOk plus {names, dmg: Set, made, xnames, bonehash,
  // mount: Map word -> [mount point numbers]} (careditor.js D and D.fit). Places this car has not got are left out (placeOk)
  api.listFor = (d, hash, place, words) => {
    const m = (d.base || {})[hash] || hash, own = new Set(((d.cars || {})[m] || {})[place] || []), dmg = d.dmg || new Set();
    const items = words.filter(w => own.has(w) || api.placeOk(d, hash, place, w)).map(w => ({w, place, own: own.has(w), drawn: !!(d.draws && d.draws.has(w)), damaged: dmg.has(w), named: !!((d.names || {})[w] || (d.xnames || {})[w])}));
    const joints = w => ((d.mount && d.mount.get && d.mount.get(w)) || []).map(i => (d.bonehash || [])[i]).filter(Boolean);
    return groups(items, {known: w => api.verdict(hash, w), est: w => api.estimateFor(hash, w, place, {model: (d.made || {})[w], joints: joints(w)})});
  };
  // a damaged part on the car: the clean one to offer instead (the factory one of the place when it is clean, else the first own
  // option that is not damaged), or ''
  api.cleanFor = (own, factory, dmg) => (factory && !dmg.has(factory) ? factory : (own || []).find(w => !dmg.has(w)) || '');
  // the chip over the 3D car after a part is put on: the true result, and for "off" the offer to take it off
  // host: the stage's element; d: the stage's 'fit' event; name(w): the part's name; onOff(w): take it off; 2.1.8 twin(w): this car's
  // own part of that place that fits in the game ({name, same}: the same name, or a look-alike) and onTwin(w): put that one on
  api.setGuns = l => { GUNS = new Set((l || []).map(g => g.w)); };
  api.isGun = w => GUNS.has(w);
  api.gunText = (j, lang = 'en') => (j && j.v === 'gun' ? gunSay(j, (k, v) => { const s = api.T(lang)('fit_' + k, v); return s && s !== 'fit_' + k ? s : String(EN[k]).replace('{n}', v ? v.n : ''); }) : '');
  api.chip = (host, d, {lang = 'en', name = w => w, onOff = null, only = '', twin = null, onTwin = null} = {}) => {
    if (!host || typeof document === 'undefined') return null;
    let el = host.querySelector('.cf-chip');
    const all = (d && d.parts) || [], pick = only || (d && d.focus) || '', list = all.some(x => x.part === pick) ? all.filter(x => x.part === pick) : pick ? [] : all;
    if (!list.length) { if (el) el.remove(); return null; }
    if (!el) { el = document.createElement('div'); el.className = 'cf-chip'; el.setAttribute('role', 'status'); host.append(el); }
    const T = api.T(lang), x = list[list.length - 1], j = x.j || {v: 'unknown'};
    const esc = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
    // 2.1.8: fitted to this car in the 3D view (the fit preview): said so, and what the game's own rule gives
    const fitted = !!(d && d.fitOn !== false && x.fit && x.fit.use);
    el.dataset.v = fitted ? 'fitted' : j.v;
    el.innerHTML = `<b>${esc(name(x.part))}</b> <span>${fitted ? `${esc(T('fit_fitted'))} · ${esc(T('fit_inGame', {why: say(j, T)}))}` : esc(say(j, T))}</span> <i class="cf-trial">${esc(T('fit_trial'))}</i>`
      + (j.v === 'off' || j.v === 'close' ? ` <button type="button" class="cf-off" data-w="${esc(x.part)}">${esc(T('fit_takeOff'))}</button>` : '');
    // 2.1.8: the car's own part that fits in the game, first in its own line, with one button
    const tw = twin && onTwin ? twin(x.part) : null;
    if (tw) el.innerHTML += `<span class="cf-twin-row"><span>${esc(T(tw.same ? 'fit_twinSame' : 'fit_twinLike', {name: tw.name}))}</span> <button type="button" class="cf-twin" data-w="${esc(x.part)}">${esc(T('fit_twinUse'))}</button></span>`;
    el.innerHTML += ` <button type="button" class="cf-x" aria-label="${esc(T('fit_dismiss'))}">×</button>`;
    el.querySelector('.cf-x').onclick = () => el.remove();
    const tb = el.querySelector('.cf-twin');
    if (tb) tb.onclick = () => { el.remove(); onTwin(x.part); };
    const off = el.querySelector('.cf-off');
    if (off && onOff) off.onclick = () => { el.remove(); onOff(x.part); };
    style();
    return el;
  };
  function style() {
    if (typeof document === 'undefined' || document.getElementById('cf-style')) return;
    const s = document.createElement('style');
    s.id = 'cf-style';
    s.textContent = '.cf-chip{position:absolute;left:50%;top:58px;transform:translateX(-50%);z-index:5;max-width:min(92%,560px);display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:7px 10px;border-radius:10px;background:rgba(14,16,22,.86);color:#fff;font:13px/1.35 system-ui,sans-serif;box-shadow:0 4px 18px rgba(0,0,0,.35)}'
      + '.cf-chip:is([data-v=fitted],[data-v=gun]){border-left:4px solid #ffb84d}.cf-chip[data-v=fits]{border-left:4px solid #3fbf6f}.cf-chip[data-v=close]{border-left:4px solid #e0b030}.cf-chip[data-v=off]{border-left:4px solid #e05050}.cf-chip[data-v=unknown]{border-left:4px solid #8a8f99}'
      + '.cf-chip button{font:inherit;border:0;border-radius:7px;padding:3px 9px;cursor:pointer}.cf-chip .cf-off{background:#e05050;color:#fff}.cf-chip .cf-x{background:transparent;color:#ccc;font-size:16px;padding:0 4px}'
      + '.cf-chip .cf-twin-row{flex-basis:100%;display:flex;flex-wrap:wrap;gap:6px;align-items:center;color:#c8f5d6}.cf-chip .cf-twin{background:#3fbf6f;color:#06210f;font-weight:700}'
      + '.cf-chip .cf-trial{font-style:normal;font-size:11px;opacity:.75;border:1px solid rgba(255,255,255,.4);border-radius:6px;padding:0 5px}';
    document.head.append(s);
  }
  return api;
});
