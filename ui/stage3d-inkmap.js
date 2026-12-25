// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Tattoos where the game has them (the figure of Custom Build, Trial, 2026-12-24).
// The game draws a tattoo on a map of the skin: one map for the body with the arms, one for the legs with the feet, one for the head. Where each picture
// lies on it (place, turn, size, strength, its inks) is in a list (/api/stage3d/more/ink); where each point of the figure's two bodies lies on the map is in
// another (/api/stage3d/more/inkmap, tools/gen_inkmap.py); a head takes the ink on its first map, the one of its skin picture. So here every worn tattoo is
// painted into one picture a map, and the skin's shader reads that picture at the skin's own map place: the ink bends with the arm, a body slider or a
// turned head, and costs one look-up a pixel however many there are. (A tattoo the list does not know goes by its body part: ui/stage3d-ink.js.)
//
//   const ink = new InkMap(THREE)
//   await ink.ready()                          the two lists, asked for once and only when a tattoo is worn -> false: not there (then nothing is known)
//   ink.known(id)                              does the list place this tattoo?
//   ink.wear(base root, slots, dress)          the skins on the stage now (dress: put the map on them, else only look) -> which of the three maps they have
//   await ink.set([id, ...])                   these and no others, the later ones over the earlier -> {drawn: [id], more: [id]}, null: a newer call came
//   ink.dispose()
const LISTS = '/api/stage3d/more/', PICTURE = hash => `/pic/i/${hash}.webp`;
const LAYERS = {b4d9d470: 0, e0622b84: 1}, HEAD = 'c31870ed', FACE = /(?:^|[/_])379efcef$/i;      // the skin of the body and arms, of the legs and feet; the head's own skin
const SIZES = [2048, 2048, 1024], NEAR = .0006, KEEP = 32;                                          // dots a map; metres: the same body; dyed pictures kept

export class InkMap {
  constructor(THREE, opt = {}) {
    this.T = THREE; this.opt = opt; this.lists = null; this.places = null; this.bodies = []; this.run = 0; this.pics = new Map(); this.gone = false;
    const small = opt.small ?? !!globalThis.matchMedia?.('(max-width: 760px)').matches;
    this.zones = SIZES.map(n => ({size: small ? n / 2 : n, key: '', canvas: null, uniforms: {tatPic: {value: null}, tatOn: {value: 0}}, on: false}));
  }

  // ---- the lists -------------------------------------------------------------------------------------------------------------------------
  ready() {
    return this.lists ||= (async () => {
      const get = async (name, as) => { const r = await fetch(LISTS + name, {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'}); if (!r.ok) throw new Error('tattoo places: ' + r.status); return r[as](); };
      const [places, map] = await Promise.all([this.opt.places || get('ink', 'json'), this.opt.map || get('inkmap', 'arrayBuffer')]);
      this.bodies = InkMap.read(map); this.places = places;
      return true;
    })().catch(() => { this.lists = null; return false; });                          // (asked again with the next tattoo)
  }
  static read(buf) {                                                                    // the bodies' map: see tools/gen_inkmap.py
    const b = new Uint8Array(buf), n = new DataView(b.buffer, b.byteOffset).getUint32(6, true);
    if (String.fromCharCode(...b.subarray(0, 6)) !== 'XINK1\n') throw new Error('tattoo map: not one');
    const head = JSON.parse(new TextDecoder().decode(b.subarray(10, 10 + n))), at = 10 + n;
    return head.meshes.map(m => {
      const one = new Uint16Array(b.slice(at + m.at * 4, at + (m.at + m.count) * 4).buffer), map = new Uint16Array(m.count * 4);         // a point: its place, and its second one (nearly always the same)
      for (let i = 0; i < m.count; i++) { map[i * 4] = map[i * 4 + 2] = one[i * 2]; map[i * 4 + 1] = map[i * 4 + 3] = one[i * 2 + 1]; }
      for (const [i, x, y] of m.two || []) { map[i * 4 + 2] = x; map[i * 4 + 3] = y; }
      return {...m, map};
    });
  }
  known(id) { return !!this.places && Object.hasOwn(this.places.items, id); }

  // ---- the skins on the stage ------------------------------------------------------------------------------------------------------------------
  // the figure's own body, or the same body under another name (a look's file with the normal body): as many points, and the marked ones at the same place
  bodyOf(o, zone) {
    const pos = (globalThis.Stage3DFit?.home || (a => a))(o.geometry.getAttribute('position')), layer = Object.keys(LAYERS)[zone], p = new this.T.Vector3();
    return this.bodies.find(m => m.layer === layer && m.count === pos.count && m.probe.every(([i, x, y, z]) => { p.fromBufferAttribute(pos, i); if (o.bindMatrix) p.applyMatrix4(o.bindMatrix); return Math.hypot(p.x - x, p.y - y, p.z - z) < NEAR; })) || null;
  }
  wear(root, slots, dress = true) {
    const have = [false, false, false], worn = new Set();
    for (const s of slots?.values?.() || []) {
      if (!s?.root) continue; worn.add(s.root);
      if (s.hidden || !s.more || s.more.headSwap || (s.more.slot !== 'face' && s.more.slot !== 'head')) continue;             // a face of the list: it has the head's own map (an animal's head has not)
      s.root.traverse(o => { if (o.isMesh && o.geometry?.getAttribute('uv')) { have[2] = true; if (dress) this.dress(o, 2, null); } });
    }
    const walk = o => {
      if (worn.has(o)) return;
      const U = o.userData;
      if (o.isMesh && !U.s3dStandIn && o.geometry?.getAttribute('position')) {
        const zone = LAYERS[U.sgLayer];
        if (zone !== undefined && o.isSkinnedMesh) {
          const m = U.s3dInkBody !== undefined && U.s3dInkOf === o.geometry ? U.s3dInkBody : (U.s3dInkOf = o.geometry, U.s3dInkBody = this.bodyOf(o, zone));
          if (m && U.sgHidden !== true) { have[zone] = true; if (dress) this.dress(o, zone, m); }
        } else if (U.sgLayer === HEAD && FACE.test(String([].concat(o.material)[0]?.name || '')) && o.geometry.getAttribute('uv')) { if (U.sgHidden !== true) have[2] = true; if (dress) this.dress(o, 2, null); }
      }
      for (const c of o.children) walk(c);
    };
    walk(root);
    this.zones.forEach((z, i) => { z.on = have[i]; });
    return have;
  }
  // the skin's material reads the map's picture where the skin has its colour. What was done to the material before stays (each layer adds its lines)
  dress(o, zone, body) {
    const T = this.T, g = o.geometry, U = this.zones[zone].uniforms;
    if (body && !g.getAttribute('tatMap')) g.setAttribute('tatMap', new T.BufferAttribute(body.map, 4, true));
    for (const m of [].concat(o.material)) {
      if (!m || m.userData.s3dTattoos === this) continue;
      const before = m.onBeforeCompile, key = m.customProgramCacheKey, own = !!body;
      m.userData.s3dTattoos = this;
      m.onBeforeCompile = (s, r) => { before?.call(m, s, r); InkMap.paint(s, U, own); };
      m.customProgramCacheKey = () => (key ? key.call(m) : '') + (own ? '|tattoos-body' : '|tattoos-head');
      m.needsUpdate = true;
    }
  }
  static paint(s, U, own) {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${own ? 'attribute vec4 tatMap; ' : ''}varying vec4 vTatMap;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvTatMap = ${own ? 'tatMap' : 'uv.xyxy'};`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec4 vTatMap; uniform sampler2D tatPic; uniform float tatOn;
vec3 tattooed(vec3 skin, vec4 m) {
  // where the map is cut a point has two places, and a triangle there is whole in one layer and torn over the map in the other: the calm one is the right one
  vec2 at = m.xy, ax = dFdx(at), ay = dFdy(at), bx = dFdx(m.zw), by = dFdy(m.zw); float run = dot(ax, ax) + dot(ay, ay), other = dot(bx, bx) + dot(by, by);
  if (other < run) { at = m.zw; ax = bx; ay = by; run = other; }
  vec3 px = dFdx(vViewPosition), py = dFdy(vViewPosition);
  if (at.x > .9995 || run > 600. * (dot(px, px) + dot(py, py))) return skin;                  // no place (the hem tucked in at the waist), or torn in both
  vec4 t = textureGrad(tatPic, at, ax, ay);
  if (t.a < .004) return skin;
  vec3 ink = pow(t.rgb / t.a, vec3(2.2)), low = skin * (ink * .95 + .035);                     // under the skin: it takes the skin's own shade, black is never quite black
  float pale = smoothstep(.05, .55, dot(ink, vec3(.2126, .7152, .0722)));
  vec3 top = ink * (.3 + .7 * min(1., dot(skin, vec3(.6))));                                      // a pale or bright ink covers the skin a little, so white shows on dark skin
  return mix(skin, mix(low, top, pale * .75), t.a * .94);
}`).replace('#include <color_fragment>', `#include <color_fragment>
${own ? 'vec4 tatAt = vTatMap;' : '#ifdef USE_MAP\nvec4 tatAt = vMapUv.xyxy;\n#else\nvec4 tatAt = vTatMap;\n#endif'}
if (tatOn > .5) diffuseColor.rgb = tattooed(diffuseColor.rgb, tatAt);`);
  }

  // ---- the pictures ----------------------------------------------------------------------------------------------------------------------------
  // A picture says how much of each ink lies where: the first ink everywhere, red: the second, blue: the third, green: its shade (128: as it is). Its inks
  // are in the place's own row; a row without inks: the picture has its colours. As a canvas, kept for the next time
  picture(row) {
    const hash = this.places.pictures[row[1]], inks = row.length > 10 ? this.places.inks[row[10]] : null, key = hash + '|' + (inks ? inks.join() : '');
    let job = this.pics.get(key);
    if (job) { this.pics.delete(key); this.pics.set(key, job); return job; }
    job = (async () => {
      const im = new Image(); im.decoding = 'async'; im.src = (this.opt.url || PICTURE)(hash); await im.decode();
      const c = document.createElement('canvas'), w = c.width = im.naturalWidth, h = c.height = im.naturalHeight, g = c.getContext('2d', {willReadFrequently: !!inks});
      g.drawImage(im, 0, 0);
      if (inks) { const d = g.getImageData(0, 0, w, h); InkMap.dye(d.data, inks); g.putImageData(d, 0, 0); }
      return c;
    })().catch(() => { this.pics.delete(key); return null; });
    this.pics.set(key, job);
    while (this.pics.size > KEEP) this.pics.delete(this.pics.keys().next().value);
    return job;
  }
  static dye(p, inks) {
    const [A, B, C] = inks.map(x => [0, 2, 4].map(i => parseInt(x.slice(i, i + 2), 16)));
    for (let i = 0; i < p.length; i += 4) {
      if (!p[i + 3]) continue;
      const second = p[i] / 255, third = p[i + 2] / 255, shade = Math.min(1.3, p[i + 1] / 127.5);
      for (let k = 0; k < 3; k++) { const x = A[k] + (B[k] - A[k]) * second; p[i + k] = Math.min(255, (x + (C[k] - x) * third) * shade); }
    }
  }

  // ---- put on ----------------------------------------------------------------------------------------------------------------------------------
  async set(ids) {
    const run = ++this.run, all = [], mine = id => this.places.items[id] || [];
    for (const id of ids) for (const row of mine(id)) if (this.zones[row[0]]?.on) all.push({id, row});
    const got = new Array(all.length); let next = 0;                                 // (four at a time: a whole sleeve of pictures does not hold up the page's own questions)
    await Promise.all(Array.from({length: 4}, async () => { while (next < all.length && run === this.run) { const i = next++; got[i] = await this.picture(all[i].row); } }));
    if (run !== this.run || this.gone) return null;
    const drawn = new Set();
    for (const [z, zone] of this.zones.entries()) {
      const rows = all.map((x, i) => ({...x, pic: got[i]})).filter(x => x.row[0] === z && x.pic), key = rows.map(x => x.id + JSON.stringify(x.row)).join('|');
      for (const x of rows) drawn.add(x.id);
      if (key === zone.key) continue;
      zone.key = key;
      if (!rows.length) { this.clear(zone); continue; }
      this.draw(zone, rows);
      await new Promise(ok => setTimeout(ok, 0));                                      // (a breath between two maps)
      if (run !== this.run || this.gone) return null;
    }
    return {drawn: ids.filter((id, i) => drawn.has(id) && ids.indexOf(id) === i), more: ids.filter((id, i) => !drawn.has(id) && ids.indexOf(id) === i)};
  }
  draw(zone, rows) {
    const n = zone.size, T = this.T;
    if (!zone.canvas) { zone.canvas = document.createElement('canvas'); zone.canvas.width = zone.canvas.height = n; }
    const g = zone.canvas.getContext('2d');
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, n, n); g.imageSmoothingQuality = 'high';
    for (const {row, pic} of rows) {
      const [, , a, b, c, d, e, f, strength, box] = row;
      g.save(); g.globalAlpha = strength;
      if (box) { g.beginPath(); g.rect(box[0] * n, box[1] * n, (box[2] - box[0]) * n, (box[3] - box[1]) * n); g.clip(); }       // (an arm's tattoo stays on the arm's part of the map)
      g.transform(a * n, b * n, c * n, d * n, e * n, f * n); g.drawImage(pic, 0, 0, 1, 1); g.restore();
    }
    let t = zone.uniforms.tatPic.value;
    // the colours stay as they are painted (the shader turns them into light), with the strength multiplied in: no dark rim where the ink ends
    if (!t) { t = new T.CanvasTexture(zone.canvas); Object.assign(t, {flipY: false, premultiplyAlpha: true, colorSpace: T.NoColorSpace || '', anisotropy: 8, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, generateMipmaps: true}); zone.uniforms.tatPic.value = t; }
    t.needsUpdate = true; zone.uniforms.tatOn.value = 1;
  }
  clear(zone) { zone.uniforms.tatOn.value = 0; zone.uniforms.tatPic.value?.dispose(); zone.uniforms.tatPic.value = null; zone.canvas = null; zone.key = ''; }
  // where a tattoo's middle lies on the skin (for the camera): the point of the figure's body nearest to it on the map, or null
  spot(id) {
    const row = this.places?.items[id]?.find(r => r[0] < 2 && this.zones[r[0]].on); if (!row) return null;
    const u = (row[2] + row[4]) / 2 + row[6], v = (row[3] + row[5]) / 2 + row[7], layer = Object.keys(LAYERS)[row[0]], m = this.bodies.find(b => b.layer === layer); let best = -1, near = 9;
    for (let i = 0; m && i < m.count; i++) { const d = Math.hypot(m.map[i * 4] / 65535 - u, m.map[i * 4 + 1] / 65535 - v); if (d < near) { near = d; best = i; } }
    return best < 0 ? null : {zone: row[0], point: best, off: near};
  }
  dispose() { this.gone = true; this.run++; for (const z of this.zones) this.clear(z); this.pics.clear(); }
}
